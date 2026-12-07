"""The set-up check (SPEC24 package 4): the reject table per pass from results that exist.

Engine fixture: the mill-data demo with the coarse numerics of ``tests/test_band_lengthwise.py``
(``COARSE``), 64 bite cells, the quick roll-stack slices of ``tests/test_band_roll_stack.py``, no
gauge control or drive section, the heat-share table off, and the schedule cut to one sheet pass
and two foil passes (S3 0.085 -> 0.050 mm on the Hitchcock bite, F1 = the case pass and F2 on the
foil bite). Three states in three spawn processes: full with ``setup_check``, full without, and
the set-up path with it (about 30 s alone on the development machine, 4 cores). Everything else
calls ``setup_check.section`` on the full result with an edited case (the product, the doubled
pass, a pass without a bite), and on hand rows: no further engine run.

Exact equality is used where the two sides run the same arithmetic in the same order (the
section on the full and on the set-up path reads equal leaves, ``tests/test_band_setup_path.py``)."""
import copy
import json
import multiprocessing
import pickle
import re
import unittest
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_products as bpr
from physicroll import band_report as brep
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll.band_plain import FLAGS, FORBIDDEN
from tests.test_band_lengthwise import COARSE, SCEN
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
VERIFY = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh'
KEEP = ('S3', 'F1', 'F2')
# package 5: this module tests the table of package 4, so the other passes are not computed on
# their own here (``tests/test_setup_check_passes.py`` tests that)
SC_INPUT = {'provenance': 'test fixture of the set-up check', 'per_pass': 'case_pass_only'}
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|setup_check\.|_m\b|_pa\b|\[|\]|->')
PCT = re.compile(r'([\d.]+) % of the limit')
VERDICT = re.compile(r"\b(OK|safe|will be rejected|will not be rejected|passes the check)\b")


def fixture(with_input=True):
    c = bd.load_case(SCEN / 'band_diagnosis_mill_data.json')
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['model_options']['thermal_sensitivity'] = 'off'
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in KEEP]
    c['setup_check'] = dict(SC_INPUT) if with_input else None
    return c


def _run(job):
    with_input, path = job
    r = bd.diagnose(fixture(with_input), path=path)
    return json.loads(bd.result_json(r))


JOBS = ((True, 'diagnosis'), (False, 'diagnosis'), (True, 'setup'))
R = {}


def setUpModule():
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=len(JOBS), mp_context=ctx) as ex:
            out = list(ex.map(_run, JOBS))
    except (BrokenProcessPool, OSError, pickle.PicklingError):
        out = [_run(j) for j in JOBS]
    R.update(zip(JOBS, out))


def full():
    return R[(True, 'diagnosis')]


def effective(product=None, doubled='keep', mutate=None):
    """The validated fixture case (as diagnose's effective case) with edits."""
    eff = bd.validate_case(fixture())
    eff['setup_check']['product'] = product
    if doubled != 'keep':
        if doubled is None:
            eff['material'].pop('final_pass_doubled', None)
        else:
            eff['material']['final_pass_doubled'] = doubled
    if mutate:
        mutate(eff)
    return eff


def every_row(sec):
    return [r for p in sec['passes'] for r in p['rows']] + sec['route_rows']


class ValidationTests(unittest.TestCase):
    def check(self, edit, text):
        c = fixture()
        edit(c)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        labels = [s['label'] for s in fixture()['schedule']]

        def no_product(c):
            c['material']['product'] = None
        self.check(no_product, 'setup_check needs a product: set material.product or '
                               'setup_check.product')
        self.check(lambda c: c['setup_check'].update(product='no_such_product'),
                   'setup_check.product must be a catalogue product id')
        self.check(lambda c: c['setup_check'].update(route_labels=['X9']),
                   "setup_check.route_labels must name schedule rows: 'X9'")
        self.check(lambda c: c['setup_check'].update(route_labels=[labels[0], labels[2]]),
                   'setup_check.route_labels must chain')
        self.check(lambda c: c['setup_check'].update(route_labels=[labels[0], labels[0]]),
                   'setup_check.route_labels must be distinct')
        self.check(lambda c: c['setup_check'].update(provenance='  '),
                   'setup_check.provenance must be a non-empty text')
        self.check(lambda c: c['setup_check'].pop('provenance'),
                   'setup_check.provenance must be given')
        self.check(lambda c: c['setup_check'].update(per_pass='some'),
                   'setup_check.per_pass must be one of')
        # SPEC24 package 7: the steps are fixed, not an input
        self.check(lambda c: c['setup_check'].update(sensitivity={'steps': 2}),
                   'setup_check.sensitivity has unknown keys')
        self.check(lambda c: c['setup_check'].update(extra=1), 'setup_check has unknown keys')

    def test_defaults_and_v1(self):
        c = fixture()
        c['setup_check'].pop('per_pass')
        out = bd.validate_case(c)['setup_check']
        self.assertEqual(out, {'provenance': SC_INPUT['provenance'], 'product': None,
                               'route_labels': None, 'targets': None, 'disturbances': None,
                               'sensitivity': None, 'along_coil': None, 'per_pass': 'all',
                               'per_pass_workers': None})
        v1 = bd.load_case(SCEN / 'band_diagnosis_bearing_order.json')
        self.assertIsNone(bd.validate_case(v1)['setup_check'])
        v1['setup_check'] = dict(SC_INPUT)
        with self.assertRaises(ValueError):
            bd.validate_case(v1)


class RouteTests(unittest.TestCase):
    def test_null_labels_on_the_mill_data_schedule(self):
        c = bd.validate_case(bd.load_case(SCEN / 'band_diagnosis_mill_data.json'))
        passes, left, _ = sc.route(c, {'route_labels': None})
        self.assertEqual([p['label'].split()[0] for p in passes],
                         ['S1', 'S2', 'S3', 'F1', 'F2'])
        self.assertEqual([x.split()[0] for x in left], ['ALT1', 'ALT2'])
        self.assertEqual([p['is_case_pass'] for p in passes],
                         [False, False, False, True, False])

    def test_empty_schedule_is_the_case_pass_alone(self):
        c = bd.validate_case(dict(fixture(), schedule=[]))
        passes, left, _ = sc.route(c, c['setup_check'])
        self.assertEqual([(p['label'], p['row_index'], p['is_case_pass']) for p in passes],
                         [('case pass', 0, True)])
        self.assertEqual(left, [])

    def test_a_zero_gauge_does_not_divide(self):
        self.assertTrue(sc._same_gauge(0.0, 0.0))
        self.assertFalse(sc._same_gauge(0.0, 1e-5))


def _hand_row(status, **kw):
    reg = next(r for r in rr.register('battery_collector_foil') if r['id'] == 'mill_force')
    row = sc._blank(reg, 'this_pass', 'P1 0.050->0.030 mm')
    row.update(status=status, value=1.2e6, value_unit='N', limit=2.0e6, limit_kind='maximum',
               limit_unit='N', margin=0.8e6, margin_fraction=0.4,
               margin_fraction_status='COMPUTED', _why='a stated reason',
               limit_source=sc._source('a standard', ('PQF-X',), 'excerpt'))
    row.update(kw)
    return row


def _hand_rows():
    out = []
    for st in rr.ROW_STATUSES:
        kw = {}
        if st == 'OUTSIDE_LIMIT':
            kw = {'margin': -0.2e6, 'margin_fraction': -0.1}
        if st in sc.MARGIN_STATUSES[2:]:
            kw = {'estimates': [{'name': 'first estimate', 'value': 1.2e6},
                                {'name': 'second estimate', 'value': 2.2e6}],
                  'value_range': [1.2e6, 2.2e6], 'margin_range': [-0.2e6, 0.8e6],
                  'estimates_of': 'two estimates of the force'}
        if st == 'CASE_PASS_ONLY':
            kw = {'case_label': 'F1 0.050->0.030 mm'}
        if st == 'INFORMATION_ONLY':
            kw = {'quantity': 'total cold reduction', 'value': 0.5, 'value_unit': 'fraction'}
        if st == 'LIMIT_ONLY_NO_MODEL':
            kw = {'final_gauge_m': 1.2e-5, 'limit': 6.0, 'limit_unit': '1/m^2'}
        if st == 'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED':
            kw = {'status_if_single': 'WITHIN_LIMIT', 'sentence_if_single': 'Some sentence.'}
        if st == 'SET_BEFORE_OR_AFTER_ROLLING':
            kw = {'arises_in': ['downstream']}
        row = _hand_row(st, **kw)
        row['sentence'] = sc.sentence(row)
        out.append(row)
    return out


class SentenceTests(unittest.TestCase):
    def test_every_status_has_a_plain_sentence(self):
        for row in _hand_rows():
            s = row['sentence']
            self.assertTrue(s.endswith('.'), s)
            self.assertIsNone(BAD_WORDS.search(s), s)
            self.assertIsNone(VERDICT.search(s), s)
            for w in FORBIDDEN:
                self.assertNotIn(w, s.lower(), s)
        for row in _hand_rows():
            row['doubtful'] = True
            self.assertTrue(sc.sentence(row).endswith(sc.DOUBTFUL_SUFFIX + '.'))

    def test_numbers_have_three_digits(self):
        self.assertEqual(sc.q(1234567.0, 'N'), '1.23 MN')
        self.assertEqual(sc.q(9.918e-8, 'm'), '0.0992 µm')
        self.assertEqual(sc.q(999.7e3, 'N'), '1000 kN')
        self.assertEqual(sc.q(1.8e-5, 'm'), '18 µm')
        self.assertEqual(sc.pass_name('S2 0.135->0.085 mm', {'entry_thickness_m': 1.35e-4,
                                                              'exit_thickness_m': 8.5e-5}),
                         'S2, 0.135 → 0.085 mm')
        self.assertEqual(sc.q(353.15, 'K'), '80 °C')
        self.assertEqual(sc.q(0.4, 'fraction'), '40 %')
        self.assertNotIn('e', sc._g(1.234e-9).replace('.', ''))

    def test_flags_have_plain_sentences(self):
        for f in sc.TOP_FLAGS:
            self.assertIn(f, FLAGS)


class EstimateTests(unittest.TestCase):
    def test_three_status_words_and_ties(self):
        def st(values, limit=10.0, kind='maximum'):
            return sc.judge([{'name': str(i), 'value': v, 'limit': limit}
                             for i, v in enumerate(values)], kind)
        self.assertEqual(st([8.0, 9.0])['status'], 'WITHIN_FOR_EVERY_ESTIMATE')
        self.assertEqual(st([11.0, 12.0])['status'], 'OUTSIDE_FOR_EVERY_ESTIMATE')
        d = st([9.0, 11.0])
        self.assertEqual(d['status'], 'DEPENDS_ON_THE_ESTIMATE')
        self.assertEqual(d['margin_range'], [-1.0, 1.0])
        self.assertAlmostEqual(d['margin_fraction'], -0.1)
        self.assertEqual(st([10.0])['status'], 'WITHIN_LIMIT')            # a tie is within
        self.assertEqual(st([10.0 * (1 + 2e-9)])['status'], 'OUTSIDE_LIMIT')
        self.assertEqual(st([3.0], (2.0, 5.0), 'window')['margin'], 1.0)
        self.assertEqual(st([4.5], (2.0, 5.0), 'window')['margin_fraction'], 0.1)

    def test_zero_limit_gives_no_fraction(self):
        j = sc.judge([{'name': 'a', 'value': -1.0, 'limit': 0.0}], 'maximum')
        self.assertEqual((j['status'], j['margin'], j['margin_fraction'],
                          j['margin_fraction_status']), ('WITHIN_LIMIT', 1.0, None,
                                                         'LIMIT_IS_ZERO'))

    def test_published_temperature_maximum(self):
        j = sc.judge([{'name': 't', 'value': 353.15, 'limit': 353.15,
                       'published_temperature_max': True}], 'maximum')
        self.assertEqual(j['status'], 'WITHIN_LIMIT')


def _no_percent_above_100(test, text):
    for m in PCT.finditer(text):
        test.assertLessEqual(float(m.group(1)), 100.0, text)


class EngineTests(unittest.TestCase):
    """The fixture result: the section, opt-in, identity across paths."""

    def test_section_shape(self):
        s = full()['setup_check']
        self.assertEqual(s['status'], sc.STATUS)
        self.assertEqual([p['label'].split()[0] for p in s['passes']], list(KEEP))
        self.assertEqual(s['route']['case_pass_label'].split()[0], 'F1')
        self.assertEqual(s['product']['chosen_from'], 'material.product')
        self.assertIn(sc.CHECKED_FLAG, full()['flags'])
        statuses = {r['status'] for r in every_row(s)}
        for st in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'CASE_PASS_ONLY', 'NO_MODEL',
                   'LIMIT_NOT_ENTERED', 'NOT_ASSESSED_NEEDS_YOUR_VALUE'):
            self.assertIn(st, statuses)
        json.dumps(s, allow_nan=False)
        for t in sc.all_sentences(s):
            self.assertIsNone(BAD_WORDS.search(t), t)
            self.assertIsNone(VERDICT.search(t), t)
            _no_percent_above_100(self, t)

    def test_every_row_status_is_allowed_by_the_register(self):
        s = full()['setup_check']
        allowed = {r['id']: r['statuses_allowed']
                   for r in rr.register('battery_collector_foil', effective())}
        for r in every_row(s):
            self.assertIn(r['status'], allowed[r['class_id']], (r['class_id'], r['label']))

    def test_a_margin_never_divides_by_zero_and_a_row_never_is_blank(self):
        for r in every_row(full()['setup_check']):
            if r['margin_fraction'] is not None and r['limit'] not in (None, []):
                lim = r['limit'] if not isinstance(r['limit'], list) else None
                if lim is not None:
                    self.assertNotEqual(lim, 0.0)
            self.assertTrue(r['sentence'])
            if r['status'] == 'NOT_ASSESSABLE':
                self.assertTrue(r['reason'], r['class_id'])

    def test_opt_in(self):
        a, b = full(), R[(False, 'diagnosis')]
        self.assertEqual(b['setup_check'], bp.not_supplied('setup_check is null or absent'))
        self.assertIsNone(b['inputs']['setup_check'])
        skip = {'setup_check', 'inputs', 'flags'}
        self.assertEqual({k: v for k, v in a.items() if k not in skip},
                         {k: v for k, v in b.items() if k not in skip})
        self.assertEqual(set(a['flags']) - set(b['flags']),
                         set(a['setup_check']['flags']))
        self.assertEqual(a['hypotheses'], b['hypotheses'])

    def test_same_table_on_the_set_up_path(self):
        """L9: the section reads only leaves both paths compute (exact)."""
        self.assertEqual(R[(True, 'setup')]['setup_check'], full()['setup_check'])

    def test_case_pass_classes(self):
        s = full()['setup_check']
        for p in s['passes']:
            rows = {r['class_id']: r for r in p['rows']}
            for cid in ('roll_kiss', 'bending_range', 'coil_ridges'):
                if p['is_case_pass']:
                    self.assertNotEqual(rows[cid]['status'], 'CASE_PASS_ONLY')
                else:
                    self.assertEqual(rows[cid]['status'], 'CASE_PASS_ONLY')
        case = next(p for p in s['passes'] if p['is_case_pass'])
        ridge = {r['class_id']: r for r in case['rows']}['coil_ridges']
        self.assertAlmostEqual(ridge['limit'], sc.critical_ridge_height(effective()), 15)


class ModelLimitTests(unittest.TestCase):
    """Point 1 to 3 of the review: limits the tool computes itself, unreliable and unstable
    chatter, temperatures."""

    def test_rows_against_a_computed_limit_say_so_and_never_head_the_table(self):
        s = full()['setup_check']
        rows = every_row(s)
        computed = [r for r in rows if r['limit_origin'] == 'computed']
        self.assertTrue(computed)
        for r in computed:
            self.assertEqual(rr.register_class(r['class_id']).limit_from, 'model')
            if r['status'] in sc.MARGIN_STATUSES or r['limit'] is not None:
                self.assertIn('computed by the tool', r['sentence'])
        self.assertIn(s['weakest']['class_id'] and
                      next(r for r in rows if r['class_id'] == s['weakest']['class_id'])[
                          'limit_origin'], sc.HEADLINE_ORIGINS)
        for p in s['passes']:
            if p['weakest']['class_id']:
                w = next(r for r in p['rows'] if r['class_id'] == p['weakest']['class_id'])
                self.assertIn(w['limit_origin'], sc.HEADLINE_ORIGINS)
        for x in s['closest_to_computed_limits']:
            r = next(r for r in rows if r['class_id'] == x['class_id'])
            self.assertIn(r['limit_origin'], ('computed', 'tool_threshold'))
        html = brep._setup_check_block(full())
        self.assertIn('Closest to a limit the tool computes itself', html)
        self.assertIn('the tool computes itself', html)

    def _chatter(self, edit):
        res = copy.deepcopy(full())
        row = next(x for x in res['schedule_sweep']['rows'] if x['label'].startswith('S3'))
        edit(row)
        s = sc.section(effective(), res)
        return {r['class_id']: r for r in s['passes'][0]['rows']}['chatter_marks']

    def test_an_unreliable_chatter_row_is_not_assessable(self):
        r = self._chatter(lambda x: x.update(chatter_reliability=
                                             'NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT'))
        self.assertEqual(r['status'], 'NOT_ASSESSABLE')
        self.assertEqual(r['reason'], 'NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT')
        self.assertIn('span model holds', r['sentence'])
        # the same rule without the key: an onset above the span-wave limit
        r2 = self._chatter(lambda x: x.update(onset_frequency_without_bite_damping_hz=1e5))
        self.assertEqual(r2['status'], 'NOT_ASSESSABLE')

    def test_unstable_at_the_lowest_speed_is_outside_not_within(self):
        def edit(x):
            x.update(critical_exit_speed_without_bite_damping_m_s=None,
                     critical_status_without_bite_damping='UNSTABLE_AT_LOWEST_SCANNED_SPEED',
                     onset_frequency_without_bite_damping_hz=None)
        r = self._chatter(edit)
        self.assertIn(r['status'], ('OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE'))
        e = next(e for e in r['estimates'] if 'without' in e['name'])
        self.assertFalse(e['within'])
        self.assertIn('unstable already at the lowest speed scanned', r['sentence'])
        stable = self._chatter(lambda x: x.update(
            critical_exit_speed_without_bite_damping_m_s=None,
            critical_status_without_bite_damping='STABLE_OVER_SCANNED_RANGE',
            onset_frequency_without_bite_damping_hz=None))
        e = next(e for e in stable['estimates'] if 'without' in e['name'])
        self.assertTrue(e['within'])

    def test_the_sweep_says_which_null_it_is(self):
        for x in full()['schedule_sweep']['rows']:
            if 'rejected' not in x:
                self.assertIn(x['critical_status_without_bite_damping'],
                              ('STABLE_OVER_SCANNED_RANGE', 'UNSTABLE_AT_LOWEST_SCANNED_SPEED',
                               'UNSTABLE_ABOVE_CRITICAL_SPEED'))
                self.assertEqual(x['critical_status_without_bite_damping'] ==
                                 'UNSTABLE_ABOVE_CRITICAL_SPEED',
                                 x['critical_exit_speed_without_bite_damping_m_s'] is not None)

    def test_a_temperature_row_has_kelvin_room_and_no_fraction(self):
        reg = next(r for r in rr.register('battery_collector_foil') if r['id'] == 'fire')
        row = sc._blank(reg, 'this_pass', 'F1 0.050->0.030 mm')
        row['pass_name'] = 'F1, 50 → 30 µm'
        row.update(sc.judge([{'name': 't', 'value': 330.15, 'limit': 353.15,
                              'published_temperature_max': True}], 'maximum'))
        row.update(value=330.15, value_unit='K', limit=353.15, limit_kind='maximum',
                   limit_unit='K')
        sc._finish(row)
        self.assertIsNone(row['margin_fraction'])
        self.assertEqual(row['margin_fraction_status'], 'TEMPERATURE_MARGIN_IN_KELVIN_ONLY')
        self.assertIn('57 °C; limit at most 80 °C', row['sentence'])
        self.assertIn('Room to the limit: 23 K.', row['sentence'])
        self.assertNotIn('%', row['sentence'])
        self.assertEqual(sc._weakest([row])['status'], 'NO_MARGIN_IN_THE_TABLE')
        self.assertEqual(sc._closest_temperature([row])['class_id'], 'fire')


class ProductAndPassTests(unittest.TestCase):
    """``section`` on the fixture result with an edited case (no further engine run)."""

    def test_doubled_last_pass(self):
        s = sc.section(effective('household_foil', None), full())
        self.assertEqual(s['route']['last_pass_doubled'], 'yes')
        self.assertEqual([p['label'].split()[0] for p in s['passes']], ['S3', 'F1'])
        doubling = [r for r in s['route_rows'] if r['treatment'] == 'DOUBLED']
        self.assertTrue(doubling)
        for r in doubling:
            self.assertEqual(r['status'], 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED')
        self.assertIn(sc.DOUBLED_FLAG, s['flags'])

    def test_either_gives_not_known(self):
        s = sc.section(effective('battery_collector_foil', None), full())
        self.assertEqual(s['route']['last_pass_doubled'], 'not_known')
        last = s['passes'][-1]
        self.assertTrue(all(r['status'] == 'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED'
                            for r in last['rows']))
        self.assertTrue(all(r['status_if_single'] in rr.ROW_STATUSES for r in last['rows']))
        self.assertNotIn('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED',
                         {r['status'] for r in s['passes'][0]['rows']})

    def test_can_body_scope_sentence_first(self):
        s = sc.section(effective('can_body_stock'), full())
        self.assertEqual(s['product_scope']['status'], 'USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE')
        self.assertTrue(s['sentences'][0].startswith('Can body stock:'))
        self.assertIn('as published in PQS-WIN99', s['sentences'][0])
        self.assertIn(sc.SCOPE_FLAG, s['flags'])
        self.assertEqual(len(s['passes']), 3)                       # the check still runs
        layered = sc.section(effective('brazing_sheet_tube'), full())
        self.assertEqual(layered['product_scope']['status'],
                         'LAYERED_STRIP_OUTSIDE_THE_TOOL_RANGE')
        self.assertIn(sc.SCOPE_FLAG, layered['flags'])

    def test_a_pass_without_a_bite(self):
        res = copy.deepcopy(full())
        row = next(x for x in res['schedule_sweep']['rows'] if x['label'].startswith('S3'))
        for k in list(row):
            if k not in ('label', 'entry_thickness_m', 'exit_thickness_m', 'exit_speed_m_s',
                         'reduction_fraction'):
                del row[k]
        row['rejected'] = 'fixture: the roll gap gave no result'
        s = sc.section(effective(), res)
        p = s['passes'][0]
        self.assertEqual(p['model_range']['status'], 'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL')
        self.assertEqual(len(p['rows']), len(s['passes'][1]['rows']))
        self.assertTrue(all(r.get('doubtful') for r in p['rows']))
        chat = {r['class_id']: r for r in p['rows']}['chatter_marks']
        self.assertEqual(chat['status'], 'NOT_ASSESSABLE')
        self.assertIn('fixture', chat['reason'])
        self.assertIn(sc.DOUBTFUL_FLAG, s['flags'])

    def test_all_27_products_every_class_once(self):
        """Register level: per product every register class is in the table once (on every
        checked pass, or once for the route) with a status its register row allows."""
        for prod in bpr.products():
            eff = effective(prod.id, False)
            s = sc.section(eff, full())
            reg = {r['id']: r for r in rr.register(prod.id, eff)}
            per_pass = [r['id'] for r in reg.values() if sc.placement(r) == 'per_pass']
            for p in s['passes']:
                self.assertEqual([r['class_id'] for r in p['rows']], per_pass, prod.id)
            route_ids = [r['class_id'] for r in s['route_rows']]
            self.assertEqual(sorted(route_ids + per_pass), sorted(reg), prod.id)
            for r in every_row(s):
                self.assertIn(r['status'], reg[r['class_id']]['statuses_allowed'],
                              (prod.id, r['class_id']))
            json.dumps(s, allow_nan=False)
            self.assertEqual(s, sc.section(eff, full()))                  # deterministic

    def test_a_row_error_is_that_rows_status(self):
        def boom(*a):
            raise KeyError('fixture')
        with mock.patch.dict(sc._EVERY_FILLERS, {'herringbone': boom}):
            s = sc.section(effective(), full())
        for p in s['passes']:
            r = {r['class_id']: r for r in p['rows']}['herringbone']
            self.assertEqual(r['status'], 'NOT_ASSESSABLE')
            self.assertIn('KeyError', r['reason'])

    def test_a_section_error_is_failed_and_the_rest_stands(self):
        with mock.patch.object(sc, 'section', side_effect=ValueError('fixture failure')):
            out = bd._setup_check(effective(), full())
        self.assertEqual(out['status'], 'FAILED')
        self.assertIn('fixture failure', out['error'])


class ReportTests(unittest.TestCase):
    def test_block_renders_every_status(self):
        rows = _hand_rows()
        sec = {'status': sc.STATUS, 'not_supplied': False, 'product': {'name': 'P'},
               'route': {'labels': ['P1'], 'left_out': [], 'checked_labels': ['P1']},
               'sentences': ['First sentence.'], 'provenance': 'test',
               'passes': [{'label': 'P1', 'is_case_pass': True,
                           'model_range': {'status': 'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL',
                                           'reasons': ['no bite']},
                           'rows': rows, 'weakest': sc._weakest(rows)}],
               'route_rows': rows, 'status_counts': {'WITHIN_LIMIT': 1},
               'limitations': ['A limitation.']}
        html = brep._setup_check_block({'setup_check': sec})
        self.assertIn('Set-up check: what the product is rejected on', html)
        for st in rr.ROW_STATUSES:
            self.assertIn(brep.SETUP_STATUS_WORDS[st], html)
        for r in rows:
            self.assertIn(brep._e(r['sentence']), html)
        self.assertNotIn('None', html)
        self.assertIn('Doubtful: no bite.', html)
        self.assertEqual(brep._setup_check_block({'setup_check': bp.not_supplied('x')}), '')
        failed = brep._setup_check_block({'setup_check': bp.failed('setup_check',
                                                                   ValueError('boom'))})
        self.assertIn('failed: setup_check: boom', failed)

    def test_fixture_report_has_the_block(self):
        html = brep.render_band_report(full())
        self.assertIn('Set-up check: what the product is rejected on', html)
        self.assertNotIn('Set-up check', brep.render_band_report(R[(False, 'diagnosis')]))


class CommittedArtifactTests(unittest.TestCase):
    def test_v1_result_carries_the_marker_and_its_html_is_unchanged(self):
        r = json.loads((ART / 'bearing-order-demo.result.json').read_text(encoding='utf-8'))
        self.assertEqual(r['case_schema'], 'physicroll.band_case.v1')
        self.assertEqual(r['setup_check'], bp.not_supplied('setup_check is null or absent'))
        # the committed page is unchanged (R.4 step 3 compares it with the previous commit);
        # here: the marker adds nothing to the page
        bare = {k: v for k, v in r.items() if k != 'setup_check'}
        self.assertEqual(brep.render_band_report(r), brep.render_band_report(bare))

    def test_demo_pair(self):
        r = json.loads((ART / 'setup-check-demo.result.json').read_text(encoding='utf-8'))
        s = r['setup_check']
        self.assertEqual(s['status'], sc.STATUS)
        self.assertEqual([p['label'].split()[0] for p in s['passes']],
                         ['S1', 'S2', 'S3', 'F1', 'F2'])
        self.assertEqual([x.split()[0] for x in s['route']['left_out']], ['ALT1', 'ALT2'])
        self.assertEqual(s['route']['case_pass_label'].split()[0], 'F2')
        html = (ART / 'setup-check-demo.report.html').read_text(encoding='utf-8')
        self.assertIn('Set-up check: what the product is rejected on', html)
        # SPEC24 package 9: a pass's weakest-margin sentence is replaced by the one-line summary
        # at the top of the part; every other sentence is on the page with the roll model's
        # estimates under their plain names (A7)
        weakest = {p['weakest']['sentence'] for p in s['passes']} - set(s['sentences'])
        names = s['passes'][-1]['estimate_names']
        for t in sc.all_sentences(s):
            if t not in weakest:
                self.assertIn(brep._e(brep.sc_plain(t, names)), html)


class HelperTests(unittest.TestCase):
    def test_verify_helper_lists_every_module(self):
        """L16: every band, set-up and reject test module is named in the local helper."""
        text = VERIFY.read_text(encoding='utf-8')
        names = sorted(p.stem for pat in ('test_band_*.py', 'test_setup_*.py',
                                          'test_reject_*.py', 'test_coil_*.py',
                                          'test_along_coil*.py',       # SPEC25 R.3
                                          'test_recipe_*.py',          # SPEC27 E.5
                                          'test_thin_*.py', 'test_spray_layout*.py',
                                          'test_literature_*.py',      # SPEC29 E.5
                                          'test_real_*.py')            # SPEC30 package 1
                       for p in (ROOT / 'tests').glob(pat))
        self.assertIn('test_setup_check', names)
        self.assertIn('test_coil_course', names)
        self.assertIn('test_recipe_search', names)
        self.assertIn('test_thin_doubled', names)
        missing = [n for n in names if not re.search(rf'tests\.{n}\b', text)]
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
