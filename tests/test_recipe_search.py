"""The recipe's pass search (SPEC27 package 2, ``physicroll/recipe_search.py``): the input
``setup_check.recipe`` and its validation, the tiers, the grid search against an exhaustive
enumeration and against the research's greedy search, the per-pass values with what binds them,
the speed window, the statuses and their sentences, and the worked numbers that do not depend on
the grid. The pins that need the 36-step grid (the grid routes, the 72-step retry, 12 µm, the
grid refinement and the friction levels) are in ``tests/test_recipe_search_worked.py``.

Fixtures: the battery-foil worked example (``band_diagnosis_battery_foil.json``, no mill data
sheet) and the mill-data scenario (``band_diagnosis_mill_data.json``), both from 260 to 18 µm,
validated, no ``diagnose``; the tension shares entered as 0.20 and 0.23 of the flow stress, the
rule section 0 item 3 of SPEC27 states its numbers for (the default takes the shares of the route
row with the nearest exit gauge; ``test_default_tension_shares`` pins what that gives). One
``NominalPassStates`` per scenario is shared by every search of that scenario; grids whose steps
divide one another share their gauges exactly (12 and 24 steps here), so each pass is solved
once.

Tolerances (L13): the search and the values compared come from the same nominal solve with the
same arguments, so a value recomputed in this module is bit-identical; the brief's pins are
printed values, so they are compared within half of their last printed digit (gauges, which are
exact grid or equal-split values, to 1e-9 relative).
"""
import copy
import itertools
import json
import math
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_signatures as bsig
from physicroll import recipe_search as rs
from physicroll import schedule_search as sch
from physicroll import setup_check as sc
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
SHARES = {'entry': 0.20, 'exit': 0.23}
PLAIN_BAD = ('None', 'null', 'n/a', 'nan', 'inf', 'NOT_', '_m_s', 'setup_check.recipe.search')
_CTX = {}


def load(name):
    old = before_a12.SCENARIOS / name          # the inputs these routes were found with
    if old.exists():
        return json.loads(old.read_text(encoding='utf-8'))
    return json.loads((ROOT / 'scenarios' / name).read_text(encoding='utf-8'))


def effective(case, **recipe):
    case = copy.deepcopy(case)
    case['setup_check'] = {'product': None, 'provenance': 'test',
                           'recipe': dict({'mode': 'propose', 'provenance': 'test'}, **recipe)}
    eff = bd.validate_case(case)
    passes, _, _ = sc.route(eff, eff['setup_check'])
    return eff, passes


def context(name, alloy=None, **recipe):
    """(case, checked passes, rules, evaluator, grid search) of a scenario (with another
    ``alloy`` where named); one nominal cache per scenario, alloy and tension rule."""
    recipe.setdefault('tension_share', SHARES)
    case = load(name)
    if alloy:
        case['material'].update(alloy=alloy, magnesium_wt_pct=None)
    eff, checked = effective(case, **recipe)
    rules = rs.resolve(eff, eff['setup_check']['recipe'], checked)
    key = (name, alloy, json.dumps(recipe['tension_share'], sort_keys=True), recipe.get('reel_range'))
    if key not in _CTX:
        _CTX[key] = bd.NominalPassStates(eff)
    ev = rs.PassEvaluator(eff, rules, _CTX[key])
    return eff, checked, rules, ev, rs.GridSearch(ev, rules)


def equal(a, b, n):
    r = (b / a) ** (1.0 / n)
    g = [a * r ** i for i in range(n + 1)]
    g[-1] = b
    return g


def plain(test, text):
    for bad in PLAIN_BAD:
        test.assertNotIn(bad, text, text)


def greedy(ev, block, h_stock, h_target, max_passes=10):
    """The research's search (P4R 4.1, the planner's prototype r01): from each gauge the
    largest reduction within the blocking tiers (a 30-point scan from 0.60 down, 12 bisections),
    the target gauge when it is within reach. A fixture, not the module's method."""
    r_cap, r_min = 0.60, 0.02

    def bad(h0, h1):
        return ev.violations(ev.evaluate(h0, h1), block)
    h, rows = h_stock, []
    while h > h_target * (1 + 1e-9) and len(rows) < max_passes:
        r_goal = 1 - h_target / h
        r_hi = min(r_cap, r_goal)
        if not bad(h, h * (1 - r_hi)):
            h = h_target if r_hi == r_goal else h * (1 - r_hi)
            rows.append(h)
            continue
        lo, hi = None, r_hi
        for i in range(1, 31):
            r = r_hi - (r_hi - r_min) * i / 30
            if not bad(h, h * (1 - r)):
                lo = r
                break
            hi = r
        if lo is None:
            return rows, 'STOPPED'
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if bad(h, h * (1 - mid)):
                hi = mid
            else:
                lo = mid
        h = h * (1 - lo)
        rows.append(h)
    return rows, ('REACHED' if h <= h_target * (1 + 1e-9) else 'MAX_PASSES')


# ============================================================================== validation
class ValidationTest(unittest.TestCase):
    """No engine: the input's messages (L1, L2, L20) and R5 (kept only when entered)."""

    def setUp(self):
        self.case = load('band_diagnosis_battery_foil.json')

    def check(self, recipe, words):
        case = copy.deepcopy(self.case)
        case['setup_check'] = {'product': None, 'provenance': 't', 'recipe': recipe}
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(case)
        self.assertIn(words, str(cm.exception))
        self.assertIn('setup_check.recipe', str(cm.exception))

    def test_messages(self):
        base = {'mode': 'propose', 'provenance': 't'}
        self.check({'mode': 'propose'}, 'provenance must be a non-empty text')
        self.check(dict(base, extra=1), 'unknown keys')
        self.check(dict(base, mode='guess'), 'mode must be one of')
        # a zero gauge is refused (L1), and so is a product gauge not below the stock
        self.check(dict(base, stock_thickness_m=0), 'stock_thickness_m must be in (0, 0.01]')
        # SPEC29 package 2: the product gauge from the lowest floor of any kind (4.0 µm per sheet)
        self.check(dict(base, final_thickness_m=0), 'final_thickness_m must be in [4e-06, 0.01)')
        self.check(dict(base, transfer_thickness_m=[0.0]), 'transfer_thickness_m[0] must be')
        self.check(dict(base, stock_thickness_m=20e-6, final_thickness_m=20e-6),
                   'final_thickness_m must be below stock_thickness_m')
        self.check(dict(base, stock_thickness_m=260e-6, final_thickness_m=18e-6,
                        transfer_thickness_m=[300e-6]), 'strictly between')
        # min_reduction >= max_reduction refused (L1)
        self.check(dict(base, min_reduction=0.3, max_reduction=0.3),
                   'min_reduction must be below max_reduction')
        self.check(dict(base, min_reduction=0.61), 'min_reduction must be below max_reduction')
        self.check(dict(base, max_reduction=0.7), 'max_reduction must be in [0.05, 0.65]')
        self.check(dict(base, min_reduction=0.01), 'min_reduction must be in [0.02, 1)')
        self.check(dict(base, max_passes=13), 'max_passes must be null or a whole number')
        self.check(dict(base, grid_steps=17), 'grid_steps must be null or a whole number')
        self.check(dict(base, flow_stress='law'), 'flow_stress must be null')
        self.check(dict(base, flow_stress=[{'exit_thickness_m': 1e-4,
                                            'mean_flow_stress_pa': 1.5e8}]),
                   'list of 2 to 12 points')
        self.check(dict(base, speed_by_gauge=[{'exit_thickness_m': 1e-4,
                                               'exit_speed_m_s': 0}]),
                   'speed_by_gauge[0].exit_speed_m_s must be')
        self.check(dict(base, tension_share={'entry': 0.2}), 'tension_share must be null or')
        self.check(dict(base, tension_share={'entry': 0.2, 'exit': 0.95}),
                   'tension_share.exit must be in (0, 0.9)')
        self.check(dict(base, reel_range='ignore'), 'reel_range must be one of')
        self.check(dict(base, blocking=['coil_limit']), 'blocking must be a list from')
        self.check(dict(base, split='greedy'), 'split must be one of')
        self.check(dict(base, friction_levels=[0.4]), 'friction_levels[0] must be in [0.5, 2]')
        self.check(dict(base, states_for='first'), 'states_for must be one of')
        self.check(dict(base, plant='sheet'), 'plant must be null or an object')
        self.check(dict(base, plant={}), 'plant.provenance must be a non-empty text')

    def test_defaults_and_kept_only_when_entered(self):
        case = copy.deepcopy(self.case)
        case['setup_check'] = {'product': None, 'provenance': 't'}
        self.assertNotIn('recipe', bd.validate_case(copy.deepcopy(case))['setup_check'])
        case['setup_check']['recipe'] = None
        self.assertNotIn('recipe', bd.validate_case(copy.deepcopy(case))['setup_check'])
        case['setup_check']['recipe'] = {'provenance': 't'}
        rc = bd.validate_case(case)['setup_check']['recipe']
        self.assertEqual(rc['mode'], 'check_entered')
        self.assertEqual((rc['reel_range'], rc['split'], rc['blocking'], rc['states_for']),
                         ('move_tension', 'equal_reductions_else_margin', [], 'last'))
        self.assertEqual(rc['transfer_thickness_m'], [])
        # SPEC29 package 12: doubled_reduction is kept only when entered (SPEC29 R3: "a new
        # case input is added to the validated case only when the case enters it")
        self.assertEqual(tuple(rc), tuple(k for k in rs.KEYS if k not in (
            'doubled_reduction', 'exit_temperature_limit_k',       # the last two: SPEC29 A14
            'last_pass_exit_temperature_limit_k')))
        case['setup_check']['recipe'] = {'provenance': 't', 'doubled_reduction': 0.4}
        self.assertEqual(bd.validate_case(case)['setup_check']['recipe']['doubled_reduction'],
                         0.4)

    def test_block_without_the_input_and_in_check_entered_mode(self):
        eff, checked = effective(self.case)
        eff['setup_check'].pop('recipe')
        self.assertEqual(sc.recipe_block(eff, {}, checked, checked),
                         {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                          'reason': 'setup_check.recipe is null or absent'})
        eff, checked = effective(self.case, mode='check_entered')
        out = sc.recipe_block(eff, {}, checked, checked)
        self.assertEqual((out['status'], out['mode'], out['search']['status']),
                         (rs.STATUS, 'check_entered', 'NOT_SUPPLIED'))


class MissingInputTest(unittest.TestCase):
    """Each source missing reads NOT_PROPOSED_NEEDS_INPUT naming its key (L2, L20); no solve."""

    def test_each_source_named(self):
        case = load('band_diagnosis_battery_foil.json')
        case['schedule'] = []
        eff, checked = effective(case)
        out = rs.section(eff, None, checked, checked)
        self.assertEqual((out['status'], out['sub_status'], out['search']['status']),
                         (rs.STATUS, 'NOT_PROPOSED_NEEDS_INPUT', 'NOT_PROPOSED_NEEDS_INPUT'))
        self.assertEqual(out['flags'], [rs.NEEDS_INPUT_FLAG])
        keys = [m['key'] for m in out['missing']]
        self.assertEqual(keys, ['setup_check.recipe.stock_thickness_m',
                                'setup_check.recipe.final_thickness_m',
                                'setup_check.recipe.flow_stress',
                                'setup_check.recipe.speed_by_gauge',
                                'setup_check.recipe.tension_share'])
        for s in out['search']['sentences']:
            plain(self, s)
        given = {'stock_thickness_m': 260e-6, 'final_thickness_m': 18e-6,
                 'flow_stress': [{'exit_thickness_m': 1e-4, 'mean_flow_stress_pa': 1.6e8},
                                 {'exit_thickness_m': 2e-5, 'mean_flow_stress_pa': 1.8e8}],
                 'speed_by_gauge': [{'exit_thickness_m': 2e-5, 'exit_speed_m_s': 10.0}],
                 'tension_share': SHARES}
        names = ['stock_thickness_m', 'final_thickness_m', 'flow_stress', 'speed_by_gauge',
                 'tension_share']
        for k in names:
            recipe = {x: given[x] for x in names if x != k}
            eff, checked = effective(case, **recipe)
            out = rs.section(eff, None, checked, checked)
            self.assertEqual([m['key'] for m in out['missing']],
                             [f'setup_check.recipe.{k}'], k)
        # a hardening law asked for and not entered
        eff, checked = effective(load('band_diagnosis_battery_foil.json'),
                                 flow_stress='hardening')
        out = rs.section(eff, None, checked, checked)
        self.assertEqual([m['key'] for m in out['missing']], ['hardening'])
        self.assertIn('work-hardening law', out['search']['sentences'][0])


# ============================================================================== battery foil
class BatteryFoilTest(unittest.TestCase):
    """The battery-foil worked example on the 24-step grid (count and equal split do not depend
    on the grid between 24 and 48 steps, SPEC27 section 0 item 3)."""

    @classmethod
    def setUpClass(cls):
        cls.eff, cls.checked, cls.rules, cls.ev, cls.gs = context(
            'band_diagnosis_battery_foil.json', grid_steps=24)
        cls.ep = rs.run_set(cls.gs, cls.rules, rs.DEFAULT_BLOCKING)
        cls.all = rs.run_set(cls.gs, cls.rules, rs.ALL_TIERS)
        _, _, cls.al_mg_rules, _, cls.al_mg_gs = context(
            'band_diagnosis_battery_foil.json', alloy='AA5182', grid_steps=24)
        cls.al_mg_all = rs.run_set(cls.al_mg_gs, cls.al_mg_rules, rs.ALL_TIERS)

    def test_worked_example_default_tiers(self):
        ep = self.ep
        self.assertEqual((ep['status'], ep['passes'], ep['split_used']),
                         ('PROPOSED', 4, 'equal_reductions'))
        for a, b in zip(ep['proposal_gauges_m'], equal(260e-6, 18e-6, 4)):
            self.assertAlmostEqual(a / b, 1.0, delta=1e-9)
        self.assertEqual(ep['proposal_gauges_m'][0], 260e-6)
        self.assertEqual(ep['proposal_gauges_m'][-1], 18e-6)
        g = ep['proposal_gauges_m']
        pins = ((858e3, 55.2, 'hitchcock'), (921e3, 59.4, 'hitchcock'),
                (1291e3, 65.6, 'experimental_mattress'), (2389e3, 75.3, 'experimental_mattress'))
        for (a, b), (force, temp, model) in zip(zip(g, g[1:]), pins):
            e = self.ev.evaluate(a, b)
            self.assertEqual(e['model'], model)
            self.assertAlmostEqual(e['force_n'], force, delta=0.5e3)
            self.assertAlmostEqual(e['strip_exit_temperature_k'] - 273.15, temp, delta=0.05)
            self.assertAlmostEqual(e['reduction'], 1 - (18 / 260) ** 0.25, delta=1e-12)
        # smallest margin 0.119, the coil limit on pass 4 (4.7 K of room)
        self.assertAlmostEqual(ep['smallest_margin'], 0.119, delta=0.0005)
        self.assertEqual(ep['smallest_margin_pass'], 4)
        self.assertEqual(ep['smallest_margin_check']['tier'], 'published_product_limit')
        self.assertAlmostEqual(ep['smallest_margin_check']['margin'], 4.7, delta=0.05)
        self.assertEqual(ep['smallest_margin_check']['margin_unit'], 'K')
        # no mark: the herringbone band is not for AA1235 (SPEC29 A9), so 48.7 % stands beside it
        self.assertEqual(ep['marks_outside'], 0)
        for a, b in zip(g, g[1:]):
            e = self.ev.evaluate(a, b)
            self.assertEqual(self.ev.violations(e, rs.ALL_TIERS), [])
            hb = next(c for c in e['checks'] if c['tier'] == 'herringbone_band')
            self.assertEqual((hb['evaluated'], hb['within'], hb['margin'], hb['limit']),
                             (False, None, None, bsig.HERRINGBONE_ELEVATED_REDUCTION))

    def test_every_tier_blocking(self):
        """The same case as an Al-Mg alloy the band is for: marks, and more passes when it stops
        a pass (the pin this test had for every alloy before SPEC29 A9)."""
        al = self.al_mg_all
        self.assertEqual((al['status'], al['passes'], al['split_used'], al['marks_outside']),
                         ('PROPOSED', 6, 'equal_reductions', 0))
        ep = rs.run_set(self.al_mg_gs, self.al_mg_rules, rs.DEFAULT_BLOCKING)
        self.assertEqual((ep['passes'], ep['marks_outside']), (4, 4))
        # of AA1235 the band adds no pass
        self.assertEqual((self.all['status'], self.all['passes']), ('PROPOSED', 4))
        g = al['proposal_gauges_m']
        for a, b in zip(g, g[1:]):
            self.assertAlmostEqual(1 - b / a, 0.359, delta=0.0005)
            self.assertLessEqual(1 - b / a, bsig.HERRINGBONE_ELEVATED_REDUCTION)
        for a, b in zip(al['grid_route_gauges_m'], al['grid_route_gauges_m'][1:]):
            self.assertLessEqual(1 - b / a, bsig.HERRINGBONE_ELEVATED_REDUCTION * (1 + 1e-9))

    def test_herringbone_blocking_caps_every_reduction(self):
        block = rs.DEFAULT_BLOCKING + ('herringbone_band',)
        r = rs.run_set(self.al_mg_gs, self.al_mg_rules, block)
        self.assertEqual(r['status'], 'PROPOSED')
        for key in ('grid_route_gauges_m', 'proposal_gauges_m'):
            g = r[key]
            for a, b in zip(g, g[1:]):
                self.assertLessEqual(1 - b / a, 0.40 * (1 + 1e-9))

    def test_grid_search_against_exhaustive_enumeration(self):
        """The dynamic programme against the v1 enumerator with an oracle on the same memoised
        evaluations, 12-step grid: same count, same route for each split criterion. The oracle
        gives one check per pass whose utilisation is 1 - margin, so the enumerator's least
        peak utilisation is the largest smallest margin."""
        block, marking = rs.DEFAULT_BLOCKING, ('model_range', 'herringbone_band')
        dp = self.gs.route(12, block, marking, retry=False)
        self.assertEqual(dp['status'], 'PROPOSED')
        grid = tuple(dp['grid'])
        choice = sch.OperatingChoice(1.0, 0.0, 0.0, 'the search\'s own rules')

        def oracle(gauges, choices):
            passes, bad = [], []
            for a, b in zip(gauges, gauges[1:]):
                res, why = self.gs.edge(a, b, block, marking)
                if res is None:
                    bad.append(why)
                util = 2.0 if res is None else 1.0 - res[1]
                passes.append({'requested_scenario': {
                    'entry_thickness_m': a, 'exit_thickness_m': b, 'entry_speed_m_s': 1.0,
                    'entry_tension_pa': 0.0, 'exit_tension_pa': 0.0},
                    'operating': {'equipment_checks': [{
                        'quantity': 'smallest_margin', 'limit': 1.0, 'predicted_value': util,
                        'status': 'WITHIN_DECLARED_LIMIT' if res else 'OUTSIDE'}]}})
            return {'declared_bounds_status': 'VIOLATED' if bad else 'INDETERMINATE',
                    'passes': passes, 'declared_bound_violations': bad,
                    'gauge_audit': {'gauge_basis': 'per_layer_full_thickness',
                                    'layer_count': 1, 'target_exit_m': gauges[-1]}}
        n = dp['passes']
        space = sch.SearchSpace(grid, (), 1, n + 1, tuple((choice,) for _ in range(n + 1)),
                                100000)
        en = sch.search_schedules(space, oracle)
        sel = en['selected']
        self.assertEqual(len(sel['gauges_m']) - 1, n)
        self.assertEqual(list(sel['gauges_m']), dp['gauges_m'])
        self.assertAlmostEqual(1 - sel['peak_normalized_utilization'], dp['smallest_margin'],
                               delta=1e-12)
        # the equal split is formed from the count alone: the same for both
        self.assertEqual(self.gs.equal_split(list(sel['gauges_m'])),
                         self.gs.equal_split(dp['gauges_m']))
        # and with every tier blocking, of an alloy the herringbone band is for
        dp2 = self.al_mg_gs.route(12, rs.ALL_TIERS, (), retry=False)
        en2 = sch.search_schedules(sch.SearchSpace(
            tuple(dp2['grid']), (), 1, dp2['passes'],
            tuple((choice,) for _ in range(dp2['passes'])), 100000),
            lambda g, c: _oracle_all(self.al_mg_gs, g))
        self.assertEqual(list(en2['selected']['gauges_m']), dp2['gauges_m'])

    def test_greedy_stops_where_the_grid_search_does_not(self):
        """SPEC27 section 0 item 3: with the model's range blocking the greedy route leaves a
        light last pass below 0.9 kN/mm and stops; the grid search finds four passes."""
        block = rs.DEFAULT_BLOCKING + ('model_range',)
        rows, status = greedy(self.ev, rs.DEFAULT_BLOCKING, 260e-6, 18e-6)
        self.assertEqual((status, len(rows)), ('REACHED', 4))
        last = self.ev.evaluate(rows[-2], rows[-1])
        self.assertLess(last['force_per_width_n_m'], bd.FOIL_LOAD_RANGE_N_M[0])
        rows, status = greedy(self.ev, block, 260e-6, 18e-6)
        self.assertEqual(status, 'STOPPED')
        r = rs.run_set(self.gs, self.rules, block)
        self.assertEqual((r['status'], r['passes']), ('PROPOSED', 4))

    def test_transfer_gauge_never_skipped(self):
        eff, checked, rules, ev, gs = context('band_diagnosis_battery_foil.json', grid_steps=24,
                                              transfer_thickness_m=[50e-6])
        r = rs.run_set(gs, rules, rs.DEFAULT_BLOCKING)
        self.assertEqual(r['status'], 'PROPOSED')
        for key in ('grid_route_gauges_m', 'proposal_gauges_m'):
            self.assertIn(50e-6, r[key])
        g = r['proposal_gauges_m']
        # 260 -> 114.0 -> 50 -> 30 -> 18 µm (SPEC27 section 0 item 3, there on the mill-data
        # scenario; the battery-foil example gives the same split)
        self.assertEqual(len(g), 5)
        for a, b in zip(g, (260e-6, math.sqrt(260e-6 * 50e-6), 50e-6, 30e-6, 18e-6)):
            self.assertAlmostEqual(a / b, 1.0, delta=1e-9)
        self.assertAlmostEqual(g[1] * 1e6, 114.0, delta=0.05)
        i = g.index(50e-6)
        # equal reductions per segment
        for seg in (g[:i + 1], g[i:]):
            red = [1 - b / a for a, b in zip(seg, seg[1:])]
            self.assertAlmostEqual(max(red), min(red), delta=1e-12)
        dp =gs.route(24, rs.DEFAULT_BLOCKING, ('model_range', 'herringbone_band'), retry=False)
        for a, b in zip(dp['gauges_m'], dp['gauges_m'][1:]):
            self.assertFalse(a > 50e-6 * (1 + 1e-9) and b < 50e-6 * (1 - 1e-9))
        # an interior gauge that rounds onto a transfer gauge is listed once (50 -> 18 µm, 18 steps)
        self.assertEqual(rs.GridSearch(ev, dict(rules, stock=(50e-6, ''), final=(18e-6, ''),
                                                transfers=[30e-6]))._grid(18).count(30e-6), 1)

    def test_binds_on_the_last_pass_and_its_window(self):
        """L27: every proposed value names what bound it; the speed window with friction held
        and no mill data sheet reads "no entered or published limit up to 40 m/s"."""
        g = self.ep['proposal_gauges_m']
        p = rs.describe_pass(self.ev, 4, g[3], g[4], rs.DEFAULT_BLOCKING,
                             'equal reductions (the split rule)', [], details=False)
        p['reduction_binds'] = rs.headroom(self.ev, g[3], rs.DEFAULT_BLOCKING)
        p['exit_speed']['window'] = rs.speed_window(self.ev, g[3], g[4], rs.DEFAULT_BLOCKING,
                                                    ends=('friction_held',))
        for k in ('gauges_binds', 'reduction_binds'):
            self.assertTrue(p[k]['what'])
        for k in ('friction', 'flow_stress', 'entry_tension', 'exit_tension', 'exit_speed'):
            self.assertTrue(p[k]['binds']['what'], k)
            self.assertTrue(p[k]['binds']['origin'], k)
        hr = p['reduction_binds']
        self.assertEqual(hr['status'], 'FOUND')
        self.assertIn('the coil limit (80 °C, published)', hr['what'])
        self.assertAlmostEqual(hr['value'], 0.525, delta=0.002)
        w = p['exit_speed']['window']['ends']['friction_held']
        self.assertEqual(w['status'], 'NO_LIMIT_UP_TO_THE_END_OF_THE_RANGE')
        self.assertIn('no entered or published limit up to 40 m/s', w['above_ends'])
        self.assertIn('the mill limits are not entered', w['above_ends'])
        for s in p['sentences'] + [w['words'], hr['words']]:
            plain(self, s)
        json.dumps(p, allow_nan=False)


def _oracle_all(gs, gauges):
    passes, bad = [], []
    for a, b in zip(gauges, gauges[1:]):
        res, why = gs.edge(a, b, rs.ALL_TIERS, ())
        if res is None:
            bad.append(why)
        passes.append({'requested_scenario': {
            'entry_thickness_m': a, 'exit_thickness_m': b, 'entry_speed_m_s': 1.0,
            'entry_tension_pa': 0.0, 'exit_tension_pa': 0.0},
            'operating': {'equipment_checks': [{
                'quantity': 'smallest_margin', 'limit': 1.0,
                'predicted_value': 2.0 if res is None else 1.0 - res[1],
                'status': 'WITHIN_DECLARED_LIMIT' if res else 'OUTSIDE'}]}})
    return {'declared_bounds_status': 'VIOLATED' if bad else 'INDETERMINATE', 'passes': passes,
            'declared_bound_violations': bad,
            'gauge_audit': {'gauge_basis': 'per_layer_full_thickness', 'layer_count': 1,
                            'target_exit_m': gauges[-1]}}


# ============================================================================== mill data
class MillDataTest(unittest.TestCase):
    """The mill-data scenario's proposed passes (the equal split of four passes, the same on
    every grid): values, the tensions the reel range moved, and the speed window with friction
    held against the entered limits."""

    @classmethod
    def setUpClass(cls):
        cls.eff, cls.checked, cls.rules, cls.ev, cls.gs = context(
            'band_diagnosis_mill_data.json', grid_steps=24)
        cls.g = equal(260e-6, 18e-6, 4)

    def test_worked_example_values_and_tensions(self):
        g = self.g
        pins = ((1017e3, 55.8), (977e3, 59.8), (1256e3, 65.5), (1557e3, 74.4))
        for (a, b), (force, temp) in zip(zip(g, g[1:]), pins):
            e = self.ev.evaluate(a, b)
            self.assertAlmostEqual(e['force_n'], force, delta=0.5e3)
            self.assertAlmostEqual(e['strip_exit_temperature_k'] - 273.15, temp, delta=0.05)
        moved = [self.ev.evaluate(a, b)['tension_moved'] for a, b in zip(g, g[1:])]
        self.assertEqual([[(m['side'], m['reel_end']) for m in x] for x in moved],
                         [[('entry', 'maximum'), ('exit', 'maximum')],
                          [('entry', 'maximum'), ('exit', 'maximum')],
                          [('exit', 'minimum')], [('exit', 'minimum')]])
        last = moved[3][0]
        self.assertAlmostEqual(last['used_pa'] / 1e6, 86.8, delta=0.05)
        self.assertAlmostEqual(last['share_of_flow_stress'], 0.48, delta=0.005)
        self.assertTrue(last['outside_plant_band'])
        self.assertIn('moved onto the rewind\'s entered minimum of 1.88 kN: 0.482 of the flow '
                      'stress, above the 0.18 to 0.44 of one plant\'s practice', last['words'])
        # a moved tension: zero margin by construction, out of the margin criterion
        e = self.ev.evaluate(g[3], g[4])
        c = [c for c in e['checks'] if c['check'] == 'exit_reel_tension_n.minimum'][0]
        self.assertTrue(c['set_by_rule'] and c['within'])
        m = self.ev.margin(e, rs.DEFAULT_BLOCKING)
        self.assertEqual(m[1]['tier'], 'published_product_limit')
        self.assertAlmostEqual(m[0], 0.141, delta=0.0005)
        p = rs.describe_pass(self.ev, 4, g[3], g[4], rs.DEFAULT_BLOCKING, 'equal reductions',
                             [], details=False)
        self.assertTrue(p['exit_tension']['binds']['set_by_rule'])
        self.assertEqual(p['exit_tension']['binds']['margin'], 0.0)
        self.assertNotEqual(p['tightest']['entered_mill_limits']['check'],
                            'exit_reel_tension_n.minimum')

    def test_grid_route_is_the_largest_smallest_margin(self):
        """Every route of the fewest passes on the 12-step grid enumerated here: the dynamic
        programme's route has the largest smallest margin, and its margin is that maximum.
        Pins the rule of SPEC27 2.2: only the check of the reel end a tension was moved onto is
        left out of the margins; the other end of that reel stays in (on the first pass the
        rewind's minimum, 0.325 below the moved exit tension)."""
        block, marking = rs.DEFAULT_BLOCKING, ('model_range', 'herringbone_band')
        # at most 0.45 a pass (fewer candidate passes to solve; the same nominal cache)
        _, _, rules, ev, gs = context('band_diagnosis_mill_data.json', grid_steps=24,
                                      max_reduction=0.45)
        dp = gs.route(12, block, marking, retry=False)
        grid, n = dp['grid'], dp['passes']
        self.assertEqual((dp['status'], n), ('PROPOSED', 6))
        best = -math.inf
        for mid in itertools.combinations(range(1, len(grid) - 1), n - 1):
            path = (0,) + mid + (len(grid) - 1,)
            ms = []
            for i, j in zip(path, path[1:]):
                if 1 - grid[j] / grid[i] > rules['max_reduction'] + rs.REDUCTION_TOL:
                    break
                res, _ = gs.edge(grid[i], grid[j], block, marking)
                if res is None:
                    break
                ms.append(res[1])
            else:
                best = max(best, min(ms))
        self.assertEqual(dp['smallest_margin'], best)
        g = dp['gauges_m']
        self.assertEqual(min(gs.edge(a, b, block, marking)[0][1]
                             for a, b in zip(g, g[1:])), best)
        e = ev.evaluate(grid[0], grid[1])
        by = {c['check']: c for c in e['checks']}
        self.assertTrue(by['exit_reel_tension_n.maximum']['set_by_rule'])
        self.assertFalse(by['exit_reel_tension_n.minimum']['set_by_rule'])
        m = ev.margin(e, block)
        self.assertEqual(m[1]['check'], 'exit_reel_tension_n.minimum')
        self.assertAlmostEqual(m[0], 0.3253, delta=0.0001)

    def test_report_minimum(self):
        """reel_range "report_minimum" (O4): a tension below the reel minimum stays at the
        rule's share; the minimum check is reported, blocks nothing and is out of the margins;
        a tension above the maximum is still moved."""
        eff, checked, rules, ev, gs = context('band_diagnosis_mill_data.json', grid_steps=24,
                                              reel_range='report_minimum')
        self.assertEqual(rules['reel_range'], 'report_minimum')
        g = self.g
        moved = [ev.evaluate(a, b)['tension_moved'] for a, b in zip(g, g[1:])]
        self.assertEqual([[(m['side'], m['reel_end']) for m in x] for x in moved],
                         [[('entry', 'maximum'), ('exit', 'maximum')],
                          [('entry', 'maximum'), ('exit', 'maximum')], [], []])
        e = ev.evaluate(g[3], g[4])
        self.assertAlmostEqual(e['src']['exit_tension_pa'],
                               0.23 * e['src']['mean_flow_stress_pa'], delta=1e-6)
        c = [c for c in e['checks'] if c['check'] == 'exit_reel_tension_n.minimum'][0]
        self.assertTrue(c['reported_only'])
        self.assertFalse(c['within'])
        self.assertIn('Reported only', c['words'])
        self.assertEqual(ev.violations(e, rs.DEFAULT_BLOCKING), [])
        m = ev.margin(e, rs.DEFAULT_BLOCKING)
        self.assertNotEqual(m[1]['check'], 'exit_reel_tension_n.minimum')
        # the move_tension evaluation of the same pass differs only through the exit tension
        self.assertLess(e['src']['exit_tension_pa'],
                        self.ev.evaluate(g[3], g[4])['src']['exit_tension_pa'])

    def test_speed_window_with_friction_held(self):
        """Pass 1 is ended by the entered power curve at 23.5 m/s exit speed, passes 2 to 4 by
        the entered 25 m/s roll speed (reached at a higher exit speed through the slip)."""
        g = self.g
        tops = (23.52, 27.29, 30.14, 35.90)
        words = ('main-drive power curve', 'maximum roll surface speed of 25 m/s',
                 'maximum roll surface speed of 25 m/s', 'maximum roll surface speed of 25 m/s')
        for (a, b), top, w in zip(zip(g, g[1:]), tops, words):
            sw = rs.speed_window(self.ev, a, b, rs.DEFAULT_BLOCKING, ends=('friction_held',))
            end = sw['ends']['friction_held']
            self.assertEqual(end['status'], 'FOUND')
            self.assertAlmostEqual(end['highest_m_s'], top, delta=0.01)
            self.assertIn(w, end['above_ends'])
            self.assertEqual(end['lowest_m_s'], 0.3)
            plain(self, end['words'])

    def test_entered_route_through_the_same_evaluation(self):
        er = rs.entered_route(self.ev, self.checked, rs.DEFAULT_BLOCKING)
        self.assertEqual([r['label'][:2] for r in er], ['S1', 'S2', 'S3', 'F1', 'F2'])
        # the plant route's reel tensions above the entered maxima (S1, S2) and the foil passes'
        # exit tension below the rewind minimum (F1, F2): outside, as the mill-limit rows say
        self.assertFalse(er[0]['within_blocking_tiers'])
        self.assertIn('entered_mill_limits', er[4]['outside'])
        for r in er:
            plain(self, r['sentence'])


# ============================================================================== end to end
class BlockTest(unittest.TestCase):
    """``section`` end to end on short searches: the block's keys, statuses and sentences."""

    def run_block(self, alloy=None, **recipe):
        recipe.setdefault('tension_share', SHARES)
        case = load('band_diagnosis_battery_foil.json')
        if alloy:
            case['material'].update(alloy=alloy, magnesium_wt_pct=None)
        eff, checked = effective(case, **recipe)
        return rs.section(eff, None, checked, checked)

    def test_proposed_block(self):
        out = self.run_block(stock_thickness_m=50e-6, final_thickness_m=30e-6, grid_steps=18,
                             friction_levels=[0.8])
        s = out['search']
        self.assertEqual((out['status'], out['sub_status'], s['status'], out['flags']),
                         (rs.STATUS, None, 'PROPOSED', [rs.PROPOSED_FLAG]))
        self.assertEqual(s['blocking'], list(rs.DEFAULT_BLOCKING))
        self.assertEqual([c['blocking'] for c in s['counts_by_tiers']],
                         [list(rs.DEFAULT_BLOCKING),
                          [t for t in rs.ALL_TIERS if t != 'herringbone_band']])
        self.assertEqual(s['marking'], ['model_range'])
        self.assertEqual(s['gauges_m'][0], 50e-6)
        self.assertEqual(s['gauges_m'][-1], 30e-6)
        self.assertEqual(len(s['passes']), len(s['gauges_m']) - 1)
        for p in s['passes']:
            for k in ('gauges_binds', 'reduction_binds'):
                self.assertTrue(p[k]['what'])
            for k in ('friction', 'flow_stress', 'entry_tension', 'exit_tension', 'exit_speed'):
                self.assertTrue(p[k]['binds']['what'])
            self.assertEqual(list(p['exit_speed']['window']['ends']),
                             ['friction_held', 'placeholder_law'])
        self.assertEqual(s['friction_levels']['levels'][0]['factor'], 0.8)
        self.assertAlmostEqual(s['friction_levels']['levels'][0]['friction'], 0.024,
                               delta=1e-15)
        self.assertIn('The pass count rests on the friction', s['friction_levels']['sentence'])
        self.assertEqual(s['grid']['steps'], 18)
        self.assertEqual(s['grid']['gauges'][0], 50e-6)
        self.assertGreater(s['grid']['solves'], 0)
        self.assertEqual(len(s['entered_route']), 5)
        self.assertEqual([t['id'] for t in s['tiers']], [t['id'] for t in rs.TIERS])
        self.assertEqual(out['inputs_used']['stock_thickness_m']['source'], 'entered')
        self.assertEqual(out['inputs_used']['tension_share'], 'entered')
        text = json.dumps(out, allow_nan=False)
        self.assertNotIn('NaN', text)
        for x in s['sentences'] + [w for p in s['passes'] for w in p['sentences']]:
            plain(self, x)
        self.assertIn('not a set-up for a mill', s['sentences'][0])

    def test_twelve_micrometre_with_the_entered_rules(self):
        """A 12 µm product gauge end to end on a coarse grid, with every rule entered: flow
        stress points, speed points, the grid route always (``split``), the herringbone band
        blocking, ``states_for`` "all"."""
        fs = [{'exit_thickness_m': 20e-6, 'mean_flow_stress_pa': 1.7e8},
              {'exit_thickness_m': 12e-6, 'mean_flow_stress_pa': 1.85e8}]
        out = self.run_block(alloy='AA5182', stock_thickness_m=20e-6, final_thickness_m=12e-6,
                             grid_steps=18, split='largest_smallest_margin', flow_stress=fs,
                             speed_by_gauge=[{'exit_thickness_m': 20e-6, 'exit_speed_m_s': 8.0}],
                             states_for='all', blocking=['herringbone_band'])
        s = out['search']
        self.assertEqual((s['status'], s['gauges_m']), ('PROPOSED', [20e-6, 12e-6]))
        self.assertEqual(s['blocking'], list(rs.DEFAULT_BLOCKING) + ['herringbone_band'])
        self.assertEqual([c['blocking'] for c in s['counts_by_tiers']],
                         [s['blocking'], list(rs.DEFAULT_BLOCKING), list(rs.ALL_TIERS)])
        self.assertEqual(s['counts_by_tiers'][0]['split_used'], 'grid_route')
        p = s['passes'][0]
        self.assertEqual(p['flow_stress']['value_pa'], 1.85e8)
        self.assertEqual(p['flow_stress']['source'], 'entered')
        self.assertEqual(p['exit_speed']['value_m_s'], 8.0)
        self.assertLessEqual(p['reduction'], bsig.HERRINGBONE_ELEVATED_REDUCTION + 1e-12)
        iu = out['inputs_used']
        self.assertEqual((iu['flow_stress'], iu['speed_by_gauge'], iu['split']),
                         ('entered', 'entered', 'largest_smallest_margin'))
        self.assertTrue(s['sentences'][0].startswith('The tool proposes 1 pass from 20 µm to '
                                                     '12 µm'))
        for x in s['sentences'] + p['sentences']:
            plain(self, x)

    def test_no_pass_from_the_stock_and_not_found(self):
        out = self.run_block(stock_thickness_m=50e-6, final_thickness_m=30e-6, grid_steps=18,
                             max_reduction=0.105, min_reduction=0.10)
        s = out['search']
        self.assertEqual(s['status'], 'NO_PASS_FROM_THE_STOCK')
        self.assertEqual(s['counts_by_tiers'][0]['retried_from_steps'], 18)
        self.assertEqual(s['passes'], [])
        self.assertEqual(out['flags'], [])
        self.assertTrue(s['counts_by_tiers'][0]['first_pass_ends'])
        self.assertIn('No first pass from the stock gauge 50 µm', s['sentences'][0])
        self.assertIn('outside the reduction rule', s['sentences'][0])
        out = self.run_block(stock_thickness_m=50e-6, final_thickness_m=30e-6, grid_steps=18,
                             max_passes=1, max_reduction=0.3)
        s = out['search']
        self.assertEqual(s['status'], 'NOT_FOUND_ON_THE_GRID')
        self.assertIn('No route of at most 1 pass was found on a grid of 36 steps',
                      s['sentences'][0])
        self.assertNotIn('no route exists', ' '.join(s['sentences']).lower())
        for x in s['sentences']:
            plain(self, x)

    def test_failed_block_leaves_the_table(self):
        eff, checked = effective(load('band_diagnosis_battery_foil.json'),
                                 tension_share=SHARES)
        eff['setup_check']['recipe']['grid_steps'] = 'x'       # an error inside the block
        out = sc.recipe_block(eff, None, checked, checked)
        self.assertEqual(out['status'], 'FAILED')
        self.assertIn('setup_check.recipe', out['error'])


if __name__ == '__main__':
    unittest.main()
