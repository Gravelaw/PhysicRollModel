"""Propose, then check (SPEC27 package 3): with ``setup_check.recipe.mode: 'propose'`` the route
the pass search proposes becomes the route of the effective case and is checked by the set-up
check itself (every pass its own lean sub-state); the search's values are compared with the
check's (``recipe.check_identity``, L9, L26).

Engine fixture: the set-up check demo (``band_diagnosis_setup_check.json``: the battery-foil
route with the mill data sheet) at the coarse numerics of ``tests/test_setup_check_passes.py``
(64 bite cells, the quick roll-stack slices, no gauge control or drive), the schedule cut to S3,
F1 and F2 with F2 as the pass under study, the sensitivity run off. The proposal: from the 50 µm
foil-mill stock to 18 µm with the plant's 30 µm transfer gauge on an 18-step grid, two proposed
foil passes, two workers. Runs: the proposal (in this process); and, in a spawn pool beside it,
the same case without the recipe, with ``mode: 'check_entered'`` and with a search that cannot
propose (one pass of at most 0.30 reduction), each with the pass under study only. Every other
test reads these results or calls the module's helpers without an engine run. About 20 s on a
4-core machine busy with another run.

Tolerances (L13): the search and the check solve the same nominal state of each pass and form
force, power and reel forces with the same arithmetic (``mill_limits.pass_quantities``):
asserted equal (measured: equal on every pass, as on the mill-data proposal of SPEC27 section
0 item 5). The strip exit temperature of the search's power balance against the engine's pass
heating: 1e-3 K, ten times the largest difference measured on the mill-data proposal (8.4e-5 K;
on this fixture 3e-9 K at most). Runs that differ only by the recipe are compared exactly.
"""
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
from physicroll import recipe_record
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from tests.test_band_lengthwise import COARSE
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
KEEP = ('S3', 'F1', 'F2')
PROPOSE = {'mode': 'propose', 'provenance': 'test: two foil passes from 50 µm',
           'stock_thickness_m': 50e-6, 'final_thickness_m': 18e-6,
           'transfer_thickness_m': [30e-6], 'grid_steps': 18}
NOT_FOUND = dict(PROPOSE, max_passes=1, max_reduction=0.30, transfer_thickness_m=[])
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|NOT_|_m_s\b|setup_check\.recipe\.search')
SRC_KEYS = sc.SUB_PASS_KEYS


def fixture(recipe=None, per_pass='all', workers=2):
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in KEEP]
    row = next(s for s in c['schedule'] if s['label'].startswith('F2'))
    for k in SRC_KEYS:
        c['pass'][k] = row[k]
    c['setup_check'].update(route_labels=None, per_pass=per_pass, per_pass_workers=workers,
                            sensitivity=None)
    if recipe is not None:
        c['setup_check']['recipe'] = copy.deepcopy(recipe)
    return c


def _json(r):
    return json.loads(bd.result_json(r))


def with_along_coil(c):
    """The along-coil inputs of the committed along-coil demo (its timeline and reel drives) on
    a fixture: the block runs on the last checked pass (SPEC27 package 4's state table)."""
    ac = bd.load_case(ROOT / 'scenarios' / 'band_diagnosis_along_coil.json')
    c['setup_check']['along_coil'] = {k: v for k, v in ac['setup_check']['along_coil'].items()
                                      if k != 'passes'}
    for k in ('entry_reel_drive', 'exit_reel_drive'):
        c['mill_limits'][k] = copy.deepcopy(ac['mill_limits'][k])
    return c


def _run(job):
    recipe = {'plain': None, 'check_entered': {'mode': 'check_entered', 'provenance': 't'},
              'not_found': NOT_FOUND, 'along_coil': PROPOSE}[job]
    c = fixture(recipe, per_pass='case_pass_only', workers=1)
    if job == 'along_coil':
        c = with_along_coil(c)
    return _json(bd.diagnose(c, path='setup'))


JOBS = ('plain', 'check_entered', 'not_found', 'along_coil')
R = {}


def setUpModule():
    ctx = multiprocessing.get_context('spawn')
    try:
        with ProcessPoolExecutor(max_workers=len(JOBS), mp_context=ctx) as ex:
            futures = [ex.submit(_run, j) for j in JOBS]
            R['propose'] = _json(bd.diagnose(fixture(PROPOSE), path='setup'))
            out = [f.result() for f in futures]
    except (BrokenProcessPool, OSError, pickle.PicklingError):
        R['propose'] = _json(bd.diagnose(fixture(PROPOSE), path='setup'))
        out = [_run(j) for j in JOBS]
    R.update(zip(JOBS, out))


def recipe(res):
    return res['setup_check']['recipe']


def setup_rows(res, label):
    p = next(p for p in res['setup_check']['passes'] if p['label'] == label)
    return {r['class_id']: r for r in p['rows']}


def check_value(row, quantity):
    return next(c['value'] for c in row['checks'] if c['quantity'] == quantity)


def without_recipe(res):
    out = copy.deepcopy(res)
    out['setup_check'].pop('recipe')
    out['inputs']['setup_check'].pop('recipe', None)
    return out


def plain(test, text):
    test.assertIsNone(BAD_WORDS.search(text), text)


class ProposedRouteTest(unittest.TestCase):
    """The proposed route is the route the set-up check checks (L26)."""

    def test_the_search_proposes_two_foil_passes(self):
        s = recipe(R['propose'])['search']
        self.assertEqual(s['status'], 'PROPOSED')
        self.assertEqual(s['gauges_m'], [50e-6, 30e-6, 18e-6])
        self.assertEqual([p['model'] for p in s['passes']], ['reduced_half_space'] * 2)

    def test_the_proposed_route_is_checked(self):
        res = R['propose']
        s = recipe(res)['search']
        labels = [rs.proposed_label(p['pass'], p) for p in s['passes']]
        self.assertEqual(labels, ['P1 50→30 µm (proposed)', 'P2 30→18 µm (proposed)'])
        sec = res['setup_check']
        self.assertEqual(sec['route']['labels'], labels)
        self.assertEqual(sec['route']['checked_labels'], labels)
        self.assertEqual([p['label'] for p in sec['passes']], labels)
        for p in sec['passes']:
            self.assertTrue(p['rows'])
        # every pass its own state: the first from its lean sub-state, the last is the pass
        # under study of the main run
        self.assertEqual(sec['per_pass_engine']['computed_labels'], labels[:1])
        self.assertEqual([p['is_case_pass'] for p in sec['passes']], [False, True])
        self.assertTrue(recipe(res)['proposal_checked'])
        self.assertIn(rs.PROPOSED_FLAG, recipe(res)['flags'])

    def test_the_entered_route_is_kept_and_not_checked(self):
        res = R['propose']
        er = recipe(res)['entered_route']
        entered = [s['label'] for s in fixture()['schedule']]
        self.assertEqual(er['labels'], entered)
        self.assertFalse(er['checked_by_the_set_up_check'])
        self.assertEqual([r['label'] for r in er['rows']], entered)
        checked = [p['label'] for p in res['setup_check']['passes']]
        self.assertFalse(set(entered) & set(checked))
        # the search-level evaluation of the entered route (package 2) is in the same block
        self.assertEqual([r['label'] for r in recipe(res)['search']['entered_route']], entered)

    def test_inputs_as_entered_and_the_effective_route_is_the_search(self):
        res = R['propose']
        entered = bd.validate_case(fixture(PROPOSE))
        self.assertEqual(res['inputs']['schedule'], entered['schedule'])
        self.assertEqual(res['inputs']['pass'], entered['pass'])
        self.assertNotIn(rs.PRE_KEY, res['inputs']['setup_check']['recipe'])
        self.assertNotIn(rs.PRE_KEY, json.dumps(res['setup_check']['recipe']))
        eff = res['effective_inputs']
        self.assertIn('proposed', eff['note'])
        s = recipe(res)['search']['passes']
        for row, p in zip(eff['schedule'], s):
            self.assertEqual(row['label'], rs.proposed_label(p['pass'], p))
            self.assertEqual(
                [row[k] for k in SRC_KEYS if k in row],
                [p['entry_thickness_m'], p['exit_thickness_m'], p['flow_stress']['value_pa'],
                 p['friction']['value'], p['entry_tension']['value_pa'],
                 p['exit_tension']['value_pa'], p['exit_speed']['value_m_s']])
        for k in SRC_KEYS:
            if k in eff['schedule'][-1]:
                self.assertEqual(eff['pass'][k], eff['schedule'][-1][k])


class IdentityTest(unittest.TestCase):
    """L9: the search's values against the check's rows, read here from the result."""

    def test_force_power_reels_model_and_temperature(self):
        res = R['propose']
        temps = {t['label']: t for t in res['thermal_check']['strip_exit_temperatures']}
        sweep = {r['label']: r for r in res['schedule_sweep']['rows']}
        for p in recipe(res)['search']['passes']:
            label = rs.proposed_label(p['pass'], p)
            rows = setup_rows(res, label)
            # the same nominal state and the same arithmetic: equal (L13)
            self.assertEqual(p['force_n'], check_value(rows['mill_force'],
                                                       'separating_force_n'))
            self.assertEqual(p['motor_power_w'], check_value(rows['mill_power'],
                                                             'motor_power_w'))
            self.assertEqual(p['entry_tension']['reel_force_n'],
                             check_value(rows['reel_tension_entry'], 'entry_reel_tension_n'))
            self.assertEqual(p['exit_tension']['reel_force_n'],
                             check_value(rows['reel_tension_exit'], 'exit_reel_tension_n'))
            self.assertEqual(p['model'], sweep[label]['bite_model'])
            # the range reported for foil passes (0.9 to 2.3 kN/mm, exits below 20 µm) marks a
            # pass, it does not stop it: the 18 µm pass here takes 0.81 kN/mm
            low = p['exit_thickness_m'] < 20e-6 and p['force_per_width_n_m'] < 0.9e6
            self.assertEqual(rows['model_domain']['status'],
                             'OUTSIDE_LIMIT' if low else 'WITHIN_LIMIT')
            # the power balance against the engine's pass heating: 1e-3 K (measured 8.4e-5 K)
            self.assertAlmostEqual(p['strip_exit_temperature_k'] - 273.15,
                                   temps[label]['value'], delta=rs.TEMPERATURE_TOLERANCE_K)

    def test_the_identity_block(self):
        ci = recipe(R['propose'])['check_identity']
        self.assertEqual(ci['status'], 'AGREES')
        self.assertEqual(len(ci['passes']), 2)
        for p in ci['passes']:
            self.assertEqual(p['status'], 'AGREES')
            by = {q['quantity']: q for q in p['quantities']}
            self.assertEqual(set(by), {'roll_force', 'main_drive_power', 'entry_reel_force',
                                       'exit_reel_force', 'strip_exit_temperature',
                                       'roll_gap_model'})
            for k in ('roll_force', 'main_drive_power', 'entry_reel_force', 'exit_reel_force'):
                self.assertEqual(by[k]['difference'], 0.0)
            self.assertLessEqual(abs(by['strip_exit_temperature']['difference']),
                                 rs.TEMPERATURE_TOLERANCE_K)
        self.assertEqual(recipe(R['propose'])['disagreements'], [])
        self.assertIsNone(recipe(R['propose'])['sub_status'])


class UnchangedTest(unittest.TestCase):
    """Without the recipe, with ``check_entered`` and with a search that cannot propose, the
    entered route is checked exactly as today."""

    def test_check_entered_equals_no_recipe(self):
        a, b = R['plain'], R['check_entered']
        self.assertEqual(a['setup_check']['recipe']['status'], 'NOT_SUPPLIED')
        self.assertEqual(recipe(b)['search']['status'], 'NOT_SUPPLIED')
        self.assertNotIn('effective_inputs', b)
        self.assertEqual(without_recipe(a), without_recipe(b))

    def test_a_search_that_cannot_propose_leaves_the_entered_route(self):
        a, b = R['check_entered'], R['not_found']
        rb = recipe(b)
        self.assertEqual(rb['search']['status'], 'NOT_FOUND_ON_THE_GRID')
        self.assertFalse(rb['proposal_checked'])
        self.assertEqual(rb['flags'], [])
        self.assertTrue(rb['entered_route']['checked_by_the_set_up_check'])
        self.assertEqual(rb['check_identity']['status'], 'NOT_SUPPLIED')
        self.assertIn('the route you entered', ' '.join(rb['sentences']))
        self.assertIn('No route of at most 1 pass was found', ' '.join(
            rb['search']['sentences']))
        self.assertNotIn('effective_inputs', b)
        self.assertEqual(without_recipe(a), without_recipe(b))
        self.assertEqual([p['label'] for p in b['setup_check']['passes']],
                         [s['label'] for s in fixture()['schedule']])


class RecordTest(unittest.TestCase):
    """SPEC27 package 4 on the engine runs above: the run row of each checked pass, read from
    the set-up table and, for a proposed pass, from the search (each value equal to its
    source); no state table without the along-coil inputs."""

    def test_the_record_of_a_proposed_route(self):
        res = R['propose']
        rb = recipe(res)
        self.assertEqual([p['label'] for p in rb['passes']],
                         [p['label'] for p in res['setup_check']['passes']])
        self.assertTrue(all(p['proposed'] for p in rb['passes']))
        self.assertEqual(rb['states'], {})
        pairs = 0
        for p in rb['passes']:
            self.assertEqual(p['counts']['by_status'], {'COMPUTED': len(recipe_record.RUN_ROWS)})
            for c in p['rows']:
                for v, src, off in recipe_record.sourced(c):
                    got = recipe_record.resolve_path(res, src)
                    self.assertEqual(v, got + off if off else got, src)
                    pairs += 1
                plain(self, c['sentence'])
        self.assertGreater(pairs, 30)
        self.assertIn('needs the along-coil inputs', ' '.join(rb['record']['sentences']))

    def test_the_state_table_of_a_proposed_route(self):
        """The wiring end to end: with along-coil inputs the record's state table forms for the
        last proposed pass, every cell of the recipe table present, none failed or not computed,
        each value read from the result equal to its source."""
        res = R['along_coil']
        rb = recipe(res)
        self.assertTrue(rb['proposal_checked'])
        last = res['setup_check']['passes'][-1]['label']
        self.assertEqual(last, 'P2 30→18 µm (proposed)')
        self.assertEqual(list(res['setup_check']['along_coil']['passes']), [last])
        self.assertEqual(list(rb['states']), [last])
        st = rb['states'][last]
        self.assertEqual(st['order'], [s for s, _, _ in recipe_record.STATES])
        self.assertEqual([c['id'] for c in st['cells']], list(recipe_record.CELL_IDS))
        self.assertEqual(rb['record']['status'], 'COMPUTED')
        bad = [c['id'] for c in st['cells'] if c['status'] not in
               ('COMPUTED', 'NEEDS_INPUT', 'NO_MODEL')]
        self.assertEqual(bad, [])
        self.assertEqual(st['counts']['by_build'], {'TODAY': 72, 'NEW': 6, 'NO_MODEL': 8})
        for c in st['cells']:
            plain(self, re.sub(r'\b[a-z_0-9]+(?:\.[a-z_0-9]+)+\b', '', c['sentence']))
            if c['build'] != 'TODAY':
                continue
            for v, src, off in recipe_record.sourced(c):
                got = recipe_record.resolve_path(res, src)
                self.assertEqual(v, got + off if off else got, src)

    def test_the_record_of_the_entered_route(self):
        rb = recipe(R['check_entered'])
        self.assertTrue(rb['passes'])
        self.assertFalse(any(p['proposed'] for p in rb['passes']))
        self.assertEqual(rb['record']['status'], 'COMPUTED')


class StatusTest(unittest.TestCase):
    """No engine: the statuses of the block, each with its plain sentence (L2)."""

    def pre(self):
        rb = copy.deepcopy(recipe(R['propose']))
        block = {k: v for k, v in rb.items()
                 if k not in ('proposal_checked', 'check_case_changes', 'check_identity',
                              'disagreements', 'sentences') + recipe_record.KEYS}
        block['flags'] = [rs.PROPOSED_FLAG]
        block['sub_status'] = None
        block['entered_route'] = {k: block['entered_route'][k] for k in ('labels', 'rows')}
        return {'block': block, 'checked': True, 'changes': [], 'reason': None}

    def test_finish_reproduces_the_block(self):
        res = R['propose']
        out = rs.finish(res, res['setup_check']['passes'], self.pre())
        # package 4 adds the record (passes, states, record) after the search's block
        block = recipe(res)
        self.assertEqual(out, {k: v for k, v in block.items() if k not in recipe_record.KEYS})

    def test_check_disagrees_with_the_search(self):
        res = copy.deepcopy(R['propose'])
        passes = res['setup_check']['passes']
        row = next(r for r in passes[1]['rows'] if r['class_id'] == 'mill_force')
        row['status'] = 'OUTSIDE_FOR_EVERY_ESTIMATE'
        # a limit that only marks, outside, is not a disagreement (the search marks it)
        hb = next(r for r in passes[0]['rows'] if r['class_id'] == 'herringbone')
        hb['status'] = 'OUTSIDE_LIMIT'
        out = rs.finish(res, passes, self.pre())
        self.assertEqual(out['sub_status'], rs.CHECK_DISAGREES)
        self.assertEqual([(d['pass'], d['class_id'], d['tier']) for d in out['disagreements']],
                         [(2, 'mill_force', 'entered_mill_limits')])
        text = ' '.join(out['sentences'])
        self.assertIn('outside a limit the search blocks on (pass 2, ', text)
        plain(self, text)
        # the published coil limit through the engine's strip exit temperature
        res2 = copy.deepcopy(R['propose'])
        t = res2['thermal_check']['strip_exit_temperatures']
        last = next(x for x in t if x['label'] == 'P2 30→18 µm (proposed)')
        last['value'] = last['published_high'] + 0.5
        out = rs.finish(res2, res2['setup_check']['passes'], self.pre())
        self.assertEqual([(d['pass'], d['class_id']) for d in out['disagreements']],
                         [(2, 'strip_exit_temperature')])
        self.assertEqual(out['check_identity']['status'], 'DIFFERS')

    def test_identity_statuses_have_sentences(self):
        res = copy.deepcopy(R['propose'])
        passes = res['setup_check']['passes']
        row = next(r for r in passes[0]['rows'] if r['class_id'] == 'mill_power')
        next(c for c in row['checks'] if c['quantity'] == 'motor_power_w')['value'] *= 1.01
        out = rs.finish(res, passes, self.pre())
        ci = out['check_identity']
        self.assertEqual((ci['status'], ci['passes'][0]['status'], ci['passes'][1]['status']),
                         ('DIFFERS', 'DIFFERS', 'AGREES'))
        self.assertIn('pass 1: main-drive power (', ci['sentence'])
        # the table did not finish: its rows are not compared, the engine's values still are
        ci = rs.finish(res, None, self.pre())['check_identity']
        self.assertEqual(ci['status'], 'AGREES')
        self.assertEqual({q['reason'] for p in ci['passes'] for q in p['quantities']
                          if q['quantity'] == 'roll_force'},
                         {'the set-up check did not finish'})
        # nothing to compare with
        out = rs.finish({}, None, self.pre())
        ci = out['check_identity']
        self.assertEqual(ci['status'], 'NOT_COMPARED')
        for st in rs.IDENTITY_STATUSES:
            s = rs.identity_sentence(st, ci['passes'])
            self.assertTrue(s)
            plain(self, s)
        for s in recipe(R['propose'])['sentences'] + recipe(R['not_found'])['sentences']:
            plain(self, s)
        json.dumps(out, allow_nan=False)


class EffectiveCaseTest(unittest.TestCase):
    """No engine: ``proposed_case`` and the guard of the hook."""

    def search(self):
        return recipe(R['propose'])['search']

    def test_the_case_is_not_changed_and_the_inputs_follow(self):
        clean = bd.validate_case(fixture(PROPOSE))
        self.assertFalse(rs.needs_processing(clean))
        # the proposed case of the fixture validates as a case
        eff, changes = rs.proposed_case(clean, self.search())
        self.assertEqual(changes, [])
        out = copy.deepcopy(eff)
        out['setup_check'].pop('recipe')
        bd.validate_case(out)
        # the inputs the proposed route changes (set on the validated case: proposed_case reads
        # only these keys of them)
        case = copy.deepcopy(clean)
        s = case['setup_check']
        s.update(per_pass='case_pass_only',
                 sensitivity={'passes': ['F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'],
                              'settings': None, 'workers': None},
                 along_coil={'passes': ['F2 0.030->0.018 mm (plant pass 2, final)']})
        case['hardening'] = {'use_computed_flow_stress': True}
        case['tribology']['use_computed_friction'] = True
        case['pass']['measured_roll_force_n'] = 1.2e6
        before = copy.deepcopy(case)
        self.assertTrue(rs.needs_processing(case))
        eff, changes = rs.proposed_case(case, self.search())
        self.assertEqual(case, before)
        s = eff['setup_check']
        self.assertEqual(s['per_pass'], 'all')
        self.assertEqual(s['sensitivity']['passes'], 'last_checked')
        self.assertEqual(s['along_coil']['passes'], 'last_checked')
        self.assertEqual(s['route_labels'], [r['label'] for r in eff['schedule']])
        self.assertFalse(eff['hardening']['use_computed_flow_stress'])
        self.assertFalse(eff['tribology']['use_computed_friction'])
        self.assertNotIn('measured_roll_force_n', eff['pass'])
        self.assertEqual(len(changes), 6)
        for x in changes:
            plain(self, x)
        # states_for 'all' puts the along-coil block on every proposed pass
        case['setup_check']['recipe']['states_for'] = 'all'
        eff, _ = rs.proposed_case(case, self.search())
        self.assertEqual(eff['setup_check']['along_coil']['passes'], 'all')
        # a supplied roll gap describes the pass under study entered: no proposed route
        case['model_options']['bite_response_override'] = {}
        with self.assertRaises(ValueError) as cm:
            rs.proposed_case(case, self.search())
        self.assertIn('bite_response_override', str(cm.exception))

    def test_needs_input_proposes_nothing(self):
        c = fixture(PROPOSE)
        c['schedule'] = []
        case = bd.validate_case(c)
        eff, block = rs.prepare(case)
        self.assertEqual(block['sub_status'], 'NOT_PROPOSED_NEEDS_INPUT')
        self.assertEqual(block['search']['status'], 'NOT_PROPOSED_NEEDS_INPUT')
        self.assertEqual({m['key'] for m in block['missing']},
                         {'setup_check.recipe.flow_stress', 'setup_check.recipe.speed_by_gauge',
                          'setup_check.recipe.tension_share'})
        pre = eff['setup_check']['recipe'].pop(rs.PRE_KEY)
        self.assertEqual(eff, case)
        self.assertFalse(pre['checked'])
        out = rs.finish({}, None, pre)
        self.assertEqual(out['sub_status'], 'NOT_PROPOSED_NEEDS_INPUT')
        self.assertIn('No passes were proposed', out['sentences'][0])
        self.assertIn('setup_check.recipe.flow_stress', out['search']['sentences'][0])

    def test_a_failed_search_is_its_own_status(self):
        case = bd.validate_case(fixture(PROPOSE))
        with mock.patch.object(rs, 'prepare', side_effect=ValueError('boom')):
            eff, proposed = bd._recipe_proposal(case)
        self.assertFalse(proposed)
        out = rs.section(eff, {}, [], [], None)
        self.assertEqual(out['status'], 'FAILED')
        self.assertIn('boom', out['error'])
        eff['setup_check']['recipe'].pop(rs.PRE_KEY)
        self.assertEqual(eff, case)
        # a proposal that cannot be made the route: the route you entered is checked
        with mock.patch.object(rs, 'proposed_case', side_effect=ValueError('no route')), \
                mock.patch.object(rs, '_block', return_value={
                    'status': rs.STATUS, 'search': {'status': 'PROPOSED', 'passes': []},
                    'flags': [rs.PROPOSED_FLAG], 'sub_status': None}):
            eff, block = rs.prepare(case)
        pre = eff['setup_check']['recipe'][rs.PRE_KEY]
        self.assertFalse(pre['checked'])
        out = rs.finish({}, None, pre)
        self.assertEqual(out['flags'], [])
        self.assertIn('could not be put through the set-up check', out['sentences'][0])
        self.assertIn('no route', out['sentences'][0])


F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
SEARCH_KEYS = {k: v for k, v in PROPOSE.items() if k not in ('mode', 'provenance')}


class DoubledLastPassTest(unittest.TestCase):
    """No engine: a product whose last pass is doubled (SPEC27 scope; SPEC24 decision 2 and
    R.5). The search stops at the gauge before doubling and says so; the doubled pass of the
    route stays the last pass of the proposed route, named and not checked."""

    def case(self, doubled=True, **recipe):
        c = bd.validate_case(fixture(dict(PROPOSE, **recipe)))
        c['material']['final_pass_doubled'] = doubled
        return c

    def rules(self, case):
        return rs.resolve(case, case['setup_check']['recipe'], rs._route_of(case)[1])

    def test_the_search_ends_at_the_gauge_before_doubling(self):
        case = self.case(final_thickness_m=None, transfer_thickness_m=[])
        r = self.rules(case)
        self.assertEqual(r['missing'], [])
        self.assertEqual(r['final'][0], 30e-6)
        d = r['doubled']
        self.assertEqual(d['status'], rs.DOUBLED_NOT_PROPOSED)
        self.assertEqual((d['doubled_label'], d['entry_thickness_m'], d['exit_thickness_m']),
                         (F2, 30e-6, 18e-6))
        self.assertEqual(d['last_pass_doubled_from'], 'material.final_pass_doubled')
        self.assertIn('does not propose the doubled pass: the proposal ends at 30 µm',
                      d['sentence'])
        self.assertIn('not your mill\'s and is not used', d['sentence'])
        plain(self, d['sentence'])
        # the product gauge entered is the exit of the doubled pass, not the end of the search
        r = self.rules(self.case(transfer_thickness_m=[]))
        self.assertEqual((r['missing'], r['final'][0]), ([], 30e-6))
        r = self.rules(self.case(final_thickness_m=20e-6, transfer_thickness_m=[]))
        self.assertEqual([k for _, k in r['missing']], ['setup_check.recipe.final_thickness_m'])
        # a transfer gauge at or below the gauge before doubling is not between the ends
        r = self.rules(self.case())
        self.assertEqual([k for _, k in r['missing']],
                         ['setup_check.recipe.transfer_thickness_m'])

    def test_without_a_route_the_gauge_before_doubling_is_asked_for(self):
        # SPEC29 package 12 (O5): without a route the gauge before doubling is proposed from
        # the product gauge per sheet (the tool's rule, 50 %); it is asked for only when the
        # product gauge is missing too ("needs input" only where an input still lacks)
        keys = dict(SEARCH_KEYS, final_thickness_m=None)
        for doubled, product, words in ((True, None, 'you entered material.final_pass_doubled'),
                                        (None, 'household_foil', 'the catalogue gives')):
            case = self.case(doubled, final_thickness_m=None)
            case['schedule'] = []
            case['setup_check']['product'] = product
            out = rs.search_case(case, rs._route_of(case)[1], **keys)
            self.assertEqual(out['status'], 'NOT_PROPOSED_NEEDS_INPUT')
            self.assertIn('setup_check.recipe.final_thickness_m', [k for _, k in out['missing']])
            d = out['doubled_pass']
            self.assertEqual(d['status'], rs.DOUBLED_NOT_PROPOSED)
            self.assertIsNone(d['entry_thickness_m'])
            self.assertIn(words, d['sentence'])
            self.assertIn('does not know the gauge before doubling', d['sentence'])
            plain(self, d['sentence'])
        self.assertEqual(d['catalogue_entry_span_m'], [23e-6, 23e-6])
        self.assertIn('The catalogue publishes 23 µm', d['sentence'])
        # with the product gauge the rule gives the gauge before doubling
        case = self.case(True)
        case['schedule'] = []
        out = rs.search_case(case, rs._route_of(case)[1], **SEARCH_KEYS)
        self.assertNotIn('setup_check.recipe.final_thickness_m',
                         [k for _, k in out['missing']])
        d = out['doubled_pass']
        self.assertAlmostEqual(d['entry_thickness_m'], 36e-6, delta=1e-15)
        self.assertEqual(d['status'], rs.DOUBLED_NOT_PROPOSED)
        plain(self, d['sentence'])

    def test_a_last_pass_not_doubled_changes_nothing(self):
        for doubled in (False, None):     # None: the catalogue's 'either' is not known
            r = self.rules(self.case(doubled))
            self.assertNotIn('doubled', r)
            self.assertEqual((r['missing'], r['final']), ([], (18e-6, 'entered')))

    def test_the_doubled_pass_stays_the_last_of_the_proposed_route(self):
        case = self.case(final_thickness_m=None, transfer_thickness_m=[])
        passes, _ = rs._route_of(case)
        block = {'doubled_pass': self.rules(case)['doubled']}
        row = rs._doubled_row(case, block, passes)
        self.assertEqual(row, next(r for r in case['schedule'] if r['label'] == F2))
        self.assertIsNone(rs._doubled_row(case, {}, passes))
        search = {'passes': recipe(R['propose'])['search']['passes'][:1]}   # 50 -> 30 µm
        eff, changes = rs.proposed_case(case, search, row)
        labels = [r['label'] for r in eff['schedule']]
        self.assertEqual(labels, ['P1 50→30 µm (proposed)', F2])
        self.assertEqual(eff['setup_check']['route_labels'], labels)
        self.assertEqual(eff['pass']['exit_thickness_m'], 30e-6)
        _, checked = rs._route_of(eff)
        self.assertEqual([p['label'] for p in checked], ['P1 50→30 µm (proposed)'])
        self.assertIn(f'{F2}, stays the last pass of the route', changes[-1])
        with self.assertRaises(ValueError):
            rs.proposed_case(case, search, dict(row, label=labels[0]))


if __name__ == '__main__':
    unittest.main()
