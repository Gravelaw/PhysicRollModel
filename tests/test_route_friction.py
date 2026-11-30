"""SPEC26 package 1: friction of a route pass backed out of its logged roll force.

The demo route S1..F2 of the set-up demo, each pass as the set-up check forms its sub-case
(``setup_check.sub_case``); one bite cache per pass for the module, so the scan points are
solved once. One coarse ``diagnose`` of a three-pass fixture (the pass under study and two
route rows on logged forces, set-up path, lean). No other full run.
"""
import copy
import json
import math
import os
import re
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain
from physicroll import band_process as bp
from physicroll import band_products
from physicroll import band_survey
from physicroll import band_width as bw
from physicroll import setup_check as sc
from tests import run_time
from tests.run_time import Reference

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = re.compile(r'\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b')
NOT_SAID = ('calibrated', 'identified', 'measured friction')
A08 = os.path.join(ROOT, 'docs', 'dev', 'gap-implementation', 'prototypes', 'route-friction',
                   'a08_flow_stress_split.json')


def _raw(name='setup_check'):
    with open(os.path.join(ROOT, 'scenarios', f'band_diagnosis_{name}.json'),
              encoding='utf-8') as fh:
        return json.load(fh)


class _Route:
    """The demo route's sub-cases, each with its own bite cache, built once."""
    passes = None

    @classmethod
    def get(cls):
        if cls.passes is None:
            case = bd.validate_case(_raw())
            rows = {r['label']: r for r in case['schedule']}
            out = {}
            for lab in case['setup_check']['route_labels']:
                sub = sc.sub_case(case, {'src': rows[lab], 'is_case_pass': lab.startswith('F2')})
                cache = bd._BiteCache(sub)
                bite = cache.get(bd._bite_pass(sub))
                out[lab[:2]] = {'sub': sub, 'cache': cache,
                                'state_model': bd.perturbed_bite_model(sub, bite),
                                'force_n': bite.separating_force_n}
            cls.passes = out
        return cls.passes


def _force_at(p, mu, scale=1.0):
    solve, _ = bp._force_solver(p['cache'], p['sub'], p['sub']['pass'], p['state_model'], scale)
    return solve(mu)


class BackOutTest(unittest.TestCase):
    """The search of 1.2 on the demo route (section 0 items 2 and 4)."""

    @classmethod
    def setUpClass(cls):
        cls.route = _Route.get()

    def test_identity_off_the_scan_points(self):
        """Section 0 item 4 (a): forward-solve at 0.0237 and 0.0371 (not scan points; the demo's
        0.03 IS the scan's middle point and is not used), back out: relative error within
        FORCE_IDENTITY_REL_TOL (1.2e-5: ten times the 1.16e-6 measured at the tolerance; 2.1e-8
        at a tenth of it, s42/p26/a07). S3 on Hitchcock refuses 0.0371 (its window ends at
        0.0317): skipped there, as the brief says."""
        done = 0
        for name, p in self.route.items():
            for mu in (0.0237, 0.0371):
                try:
                    force = _force_at(p, mu)
                except ValueError:
                    self.assertEqual((name, mu), ('S3', 0.0371))
                    continue
                r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], force,
                                      state_model=p['state_model'])
                self.assertEqual(r['status'], 'FOUND', (name, mu))
                self.assertLessEqual(abs(r['value'] / mu - 1), bp.FORCE_IDENTITY_REL_TOL,
                                     (name, mu))
                self.assertLessEqual(abs(r['residual_ln']), bp.FORCE_TOL_LN)
                lo, hi = r['bracket']
                self.assertTrue(lo <= r['value'] <= hi)
                done += 1
        self.assertEqual(done, 9)

    def test_reach_above_names_the_flattening_limit(self):
        """S3 on the sheet model: 1.10 times the force at 0.03 has no friction in Hitchcock's
        range (section 0 item 4 (c): reach 1.07); the status names the flattening limit."""
        p = self.route['S3']
        r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], 1.10 * p['force_n'],
                              state_model='hitchcock')
        self.assertEqual(r['status'], 'ABOVE_MODEL_REACH')
        self.assertIn('flattening', r['reach']['edge_reason'])
        self.assertIn('max_radius_ratio', r['reach']['edge_model_message'])
        self.assertLess(r['reach']['force_at_edge_n'], 1.10 * p['force_n'])
        self.assertGreater(r['reach']['force_at_edge_n'], p['force_n'])
        self.assertIsNone(r['value'])

    def test_reach_above_under_auto_takes_the_foil_model(self):
        """With 'auto' (the demo's option) the same S3 force is reached by the foil model, and
        the sheet model refuses that friction, so the engine would derive the foil bite there:
        FOUND on the experimental foil model (the rule of 1.2)."""
        p = self.route['S3']
        r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], 1.10 * p['force_n'])
        self.assertEqual(r['status'], 'FOUND')
        self.assertEqual(r['model'], 'experimental_mattress')
        self.assertEqual(r['tried'][0]['status'], 'ABOVE_MODEL_REACH')

    def test_reach_below_on_f2(self):
        p = self.route['F2']
        r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], 0.15 * p['force_n'])
        self.assertEqual(r['status'], 'BELOW_MODEL_REACH')
        self.assertGreater(r['reach']['force_at_edge_n'], 0.15 * p['force_n'])
        self.assertIn('move together', r['reach']['edge_reason'])

    def test_flow_stress_ends_against_section_0(self):
        """Section 0 item 4 (b), +-5 % flow stress (re-solved): S1 +11.9/-10.7 %, S2
        +11.7/-11.0, S3 +7.7/-7.3, F1 +6.6/-6.1, F2 +6.7/-6.0, within 0.5 percentage points."""
        table = {'S1': (11.9, -10.7), 'S2': (11.7, -11.0), 'S3': (7.7, -7.3),
                 'F1': (6.6, -6.1), 'F2': (6.7, -6.0)}
        for name, (lower, higher) in table.items():
            p = self.route[name]
            main = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], p['force_n'],
                                     state_model=p['state_model'])
            src = p['sub']['pass']
            lo = bp._end(p['cache'], p['sub'], dict(src, measured_roll_force_n=p['force_n']),
                         main, 0.95)
            hi = bp._end(p['cache'], p['sub'], dict(src, measured_roll_force_n=p['force_n']),
                         main, 1.05)
            self.assertAlmostEqual(100 * lo['change_fraction'], lower, delta=0.5, msg=name)
            self.assertAlmostEqual(100 * hi['change_fraction'], higher, delta=0.5, msg=name)

    def test_model_dependence(self):
        """Section 0 item 4 (d), quoted in the register (L-FORCE-03) and the guide: the demo
        force of S1, S2, S3 through the experimental foil model gives 8.7, 7.0 and 2.5 % less
        friction than the sheet model's 0.03 (within 0.5 percentage points)."""
        for name, drop in (('S1', -8.7), ('S2', -7.0), ('S3', -2.5)):
            p = self.route[name]
            r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], p['force_n'],
                                  state_model='mattress')
            self.assertEqual(r['status'], 'FOUND')
            self.assertAlmostEqual(100 * (r['value'] / 0.03 - 1), drop, delta=0.5, msg=name)

    def test_flow_stress_from_the_hardening_law(self):
        """A route row without a flow stress takes the law's value before the back-out; its
        source reads hardening_law (and so does every row: the law replaces every pass)."""
        p = self.route['F2']
        raw = _raw()
        raw['setup_check'] = None
        raw['hardening'] = {'law': 'voce', 'provenance': 'synthetic (not fitted)',
                            'initial_stress_pa': 1e8, 'saturation_stress_pa': 2.6e8,
                            'characteristic_strain': 0.6, 'stage_iv_slope_pa': 1e7,
                            'prior_equivalent_strain': 0.0, 'reference_thickness_m': 2.6e-4,
                            'use_computed_flow_stress': True}
        raw['schedule'] = [dict(r, mean_flow_stress_pa=None, measured_roll_force_n=p['force_n'],
                                measured_provenance='test')
                           for r in raw['schedule'] if r['label'].startswith('F2')]
        case = bd.validate_case(raw)
        eff = copy.deepcopy(case)
        out = bd._process_inputs(eff, bd._BiteCache(eff), [])
        row = out['route_friction']['rows'][0]
        self.assertEqual(row['flow_stress_source'], 'hardening_law')
        self.assertEqual(row['friction_source'], 'entered')
        self.assertEqual(row['flow_stress_used_pa'], eff['schedule'][0]['mean_flow_stress_pa'])
        self.assertIn('your hardening law gives', row['words'])

    def test_auto_rule_on_f1(self):
        """F1, 'auto': Hitchcock accepts only 0.0095 to 0.016 and cannot reach the force; the
        foil model's root; Hitchcock refuses it, so the pass's model is the foil model."""
        p = self.route['F1']
        r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], p['force_n'])
        self.assertEqual(r['status'], 'FOUND')
        self.assertEqual(r['model'], 'experimental_mattress')
        self.assertEqual(r['tried'][0]['model'], 'hitchcock')
        self.assertEqual(r['tried'][0]['status'], 'ABOVE_MODEL_REACH')
        self.assertAlmostEqual(r['value'], 0.03, delta=0.03 * bp.FORCE_IDENTITY_REL_TOL)
        with self.assertRaises(ValueError):
            _force_at(dict(p, state_model='hitchcock'), r['value'])

    def test_model_switch_status(self):
        """'auto': a foil-model root that the sheet model accepts is not filled (the engine
        would derive the sheet bite there, whose force differs): MODEL_SWITCH_AT_THIS_FRICTION;
        stated values (a stand-in cache: the sheet model gives 1 MN at 0.03 and stops at 0.05,
        the foil model 4 MN at 0.03)."""
        class Cache:
            def state(self, bite_pass, model=None):
                mu = bite_pass.friction_coefficient
                if model == 'hitchcock':
                    if mu > 0.05:
                        raise ValueError('Coulomb shear exceeds material shear yield')
                    return {'force_n': 1e6 * mu / 0.03}
                return {'force_n': 4e6 * mu / 0.03}
        case = copy.deepcopy(self.route['F2']['sub'])
        r = bp.route_back_out(Cache(), case, case['pass'], 3e6)
        self.assertEqual(r['status'], 'MODEL_SWITCH_AT_THIS_FRICTION')
        self.assertIsNone(r['value'])
        self.assertAlmostEqual(r['value_in_this_model'], 0.0225, delta=1e-6)
        self.assertEqual(r['tried'][0]['status'], 'ABOVE_MODEL_REACH')
        self.assertIn('shear strength', r['tried'][0]['reach']['edge_reason'])

    def test_rejects_and_not_converged(self):
        def never(mu):
            raise ValueError('slab/Hitchcock bite domain requires exit thickness >= 2e-05 m')
        r = bp.friction_from_force(never, 1e6)
        self.assertEqual(r['status'], 'MODEL_REJECTS_THE_PASS')
        self.assertIn('exit gauge', r['reach']['edge_reason'])

        def flat_then_hole(mu):            # accepted at the scan points, refused between them
            grid = [math.exp(math.log(0.003) + math.log(100) * i / 12) for i in range(13)]
            if not any(abs(mu / g - 1) < 1e-12 for g in grid):
                raise ValueError('no unique interior neutral point')
            return 1e6 * mu / 0.03
        r = bp.friction_from_force(flat_then_hole, 1.07e6)
        self.assertEqual(r['status'], 'NOT_CONVERGED')

    def test_identity_is_one_back_out_per_key(self):
        """The fill: a schedule row equal to the pass gets the identical friction (memo) and
        stays the case pass; the pass's own friction is the back-out bit for bit."""
        p = self.route['F2']
        case = copy.deepcopy(p['sub'])
        row = dict(case['pass'], label='F2', friction_coefficient=None,
                   measured_roll_force_n=p['force_n'] * 1.01, measured_provenance='test')
        row.pop('width_m')
        row.pop('work_roll_radius_m')
        case['pass'].update(friction_coefficient=None, measured_roll_force_n=p['force_n'] * 1.01,
                            measured_provenance='test')
        case['schedule'] = [row]
        flags = []
        block = bp.route_friction(case, p['cache'], flags)
        out = bp.route_friction_finish(block, case)
        self.assertEqual(case['pass']['friction_coefficient'],
                         case['schedule'][0]['friction_coefficient'])
        self.assertTrue(out['rows'][1]['is_case_pass'])
        self.assertTrue(bw.is_case_pass(case, case['schedule'][0]))
        self.assertIn(bp.ROUTE_FRICTION_FLAG, flags)
        self.assertEqual(case['pass']['friction_coefficient'], out['rows'][0]['back_out']['value'])

    def test_entered_friction_is_kept_bit_for_bit(self):
        """L24: an entered friction is used as entered; the backed-out value is shown beside."""
        p = self.route['F2']
        case = copy.deepcopy(p['sub'])
        entered = 0.0287654321
        case['pass'].update(friction_coefficient=entered, measured_roll_force_n=p['force_n'],
                            measured_provenance='test')
        block = bp.route_friction(case, p['cache'], [])
        out = bp.route_friction_finish(block, case)
        self.assertIs(case['pass']['friction_coefficient'], entered)
        row = out['rows'][0]
        self.assertEqual(row['friction_source'], 'entered')
        self.assertEqual(row['friction_used'], entered)
        self.assertAlmostEqual(row['difference_fraction'], 0.03 / entered - 1, delta=1e-4)
        self.assertIn('as you entered it', row['words'])

    def test_failed_back_out_stops_with_a_plain_message(self):
        """O5: no other model's number and no default; the run stops naming the pass."""
        p = self.route['F2']
        case = copy.deepcopy(p['sub'])
        case['pass'].update(friction_coefficient=None, measured_roll_force_n=0.15 * p['force_n'],
                            measured_provenance='test')
        with self.assertRaises(ValueError) as cm:
            bp.route_friction(case, p['cache'], [])
        msg = str(cm.exception)
        for part in ('the pass under study', 'Enter a friction for this pass',
                     'logged roll force of', 'below what'):
            self.assertIn(part, msg)
        self.assertEqual(TOKEN.findall(msg), [])
        self.assertIsNone(case['pass']['friction_coefficient'])


class PassRecordsFallbackTest(unittest.TestCase):
    def test_rejected_start_now_finds_the_root(self):
        """Fault 8 (a): S2 from a start of 0.01 (refused by Hitchcock) gave NOT_FOUND although a
        root exists; the bracketed search now finds it and says so."""
        p = _Route.get()['S2']
        solve, base = bp._force_solver(p['cache'], p['sub'], p['sub']['pass'], 'hitchcock')
        solver = bp._Solver(lambda mu, ys: p['cache'].state(
            bp.replace(base, friction_coefficient=mu,
                       mean_flow_stress_pa=base.mean_flow_stress_pa * ys), model='hitchcock'))
        sec = bp._secant_force(solver, 0.01, p['force_n'])
        self.assertEqual(sec['status'], 'NOT_FOUND')
        r = bp._bracketed_force(solver, p['force_n'], sec)
        self.assertEqual(r['status'], 'FOUND')
        self.assertEqual(r['search'], 'bracketed')
        self.assertAlmostEqual(r['value'], 0.03, delta=0.03 * bp.FORCE_IDENTITY_REL_TOL)
        self.assertIn('rejected', r['secant_reason'])


_GRID = [math.exp(math.log(bp.IDENT_BRACKET[0]) + math.log(bp.IDENT_BRACKET[1] /
                                                        bp.IDENT_BRACKET[0]) * i
                  / (bp.FORCE_SCAN_POINTS - 1)) for i in range(bp.FORCE_SCAN_POINTS)]


def _stub(window, slope=1.0):
    """A solver accepting scan indices ``window`` (and frictions between them), force
    1 MN * (mu/0.03)**slope; refused elsewhere."""
    lo, hi = _GRID[window[0]], _GRID[window[-1]]

    def solve(mu):
        if not lo * (1 - 1e-12) <= mu <= hi * (1 + 1e-12):
            raise ValueError('Coulomb shear exceeds material shear yield')
        return 1e6 * (mu / 0.03) ** slope
    return solve


class ScanRootTest(unittest.TestCase):
    """Review: a root on an accepted scan point is found whatever its neighbours are."""

    def _check(self, solve, i, others=()):
        force = solve(_GRID[i])
        r = bp.friction_from_force(solve, force)
        self.assertEqual(r['status'], 'FOUND', r)
        self.assertEqual(r['value'], _GRID[i])
        self.assertEqual(r['residual_ln'], 0.0)
        self.assertEqual(r['bracket'], [_GRID[i], _GRID[i]])
        self.assertEqual(r['solves'], bp.FORCE_SCAN_POINTS)    # the scan only
        self.assertEqual(r['reach']['accepted_friction_on_scan'],
                         [_GRID[min(others + (i,))], _GRID[max(others + (i,))]])
        return r

    def test_root_on_the_last_first_and_an_interior_accepted_point(self):
        self._check(_stub(range(4, 7)), 6, (4,))              # last accepted, refused above
        self._check(_stub(range(4, 7)), 4, (6,))              # first accepted, refused below
        self._check(_stub(range(4, 7)), 5, (4, 6))            # interior
        self._check(_stub(range(5, 13)), 5, (12,))            # next to a refused one, below

    def test_within_tolerance_takes_the_smallest_residual(self):
        """Two accepted points within FORCE_TOL_LN (a flat stretch): the smaller residual."""
        def flat(mu):
            if mu > _GRID[7] * (1 + 1e-12):
                raise ValueError('Coulomb shear exceeds material shear yield')
            k = min(range(13), key=lambda j: abs(math.log(mu / _GRID[j])))
            return 1e6 * math.exp({6: 4e-7, 7: -2e-7}.get(k, -0.1 * (7 - k)))
        r = bp.friction_from_force(flat, 1e6)
        self.assertEqual((r['status'], r['value']), ('FOUND', _GRID[7]))
        self.assertAlmostEqual(r['residual_ln'], -2e-7, delta=1e-15)

    def test_sign_change_across_a_refused_stretch(self):
        """Below the logged force under a refused stretch, above it after: never an Illinois
        step on two points of one sign; the stretch's edges are searched, and with no
        accepted friction there NOT_CONVERGED names the two scan points."""
        def holed(mu):
            if _GRID[6] * (1 + 1e-12) < mu < _GRID[9] * (1 - 1e-12):
                raise ValueError('no unique interior neutral point')
            return 1e6 * mu / 0.03
        r = bp.friction_from_force(holed, 1e6 * 0.06 / 0.03)
        self.assertEqual(r['status'], 'NOT_CONVERGED')
        self.assertEqual(r['bracket'], [_GRID[6], _GRID[9]])
        self.assertIn('passes the logged force', r['reason'])

        def narrower(mu):                                    # accepted again from 0.05
            if _GRID[6] * (1 + 1e-12) < mu < 0.05:
                raise ValueError('no unique interior neutral point')
            return 1e6 * mu / 0.03
        r = bp.friction_from_force(narrower, 1e6 * 0.055 / 0.03)
        self.assertEqual(r['status'], 'FOUND')
        self.assertAlmostEqual(r['value'], 0.055, delta=0.055 * bp.FORCE_IDENTITY_REL_TOL)

    def test_the_reported_case_on_the_sheet_model(self):
        """The set-up demo's S3 on the sheet (Hitchcock) model, whose accepted window ends at the
        scan point nearest 0.03: the force there (883733.66 N, as the search evaluates it) gave
        NOT_CONVERGED; it is found at that scan point."""
        p = _Route.get()['S3']
        mu = min(_GRID, key=lambda m: abs(m - 0.03))
        solve, _ = bp._force_solver(p['cache'], p['sub'], p['sub']['pass'], 'hitchcock')
        force = solve(mu)
        self.assertAlmostEqual(force, 883733.6616793188, delta=1.0)
        with self.assertRaises(ValueError):
            solve(_GRID[_GRID.index(mu) + 1])                 # the next scan point is refused
        r = bp.route_back_out(p['cache'], p['sub'], p['sub']['pass'], force,
                              state_model='hitchcock')
        self.assertEqual(r['status'], 'FOUND')
        self.assertEqual(r['value'], mu)
        self.assertEqual(r['residual_ln'], 0.0)
        self.assertEqual(r['bracket'], [mu, mu])
        self.assertEqual(r['reach']['accepted_friction_on_scan'][1], mu)


class ResultTextTest(unittest.TestCase):
    """Review: no result value is a docstring (its text depends on the Python version: 3.13
    strips the common indentation at compile time, older versions keep it)."""
    DOCSTRING_TRACE = re.compile(r'``|\n {4}')

    def test_no_committed_result_carries_a_docstring(self):
        folder = os.path.join(ROOT, 'artifacts', 'band_diagnosis')
        names = sorted(n for n in os.listdir(folder) if n.endswith('.result.json'))
        self.assertGreaterEqual(len(names), 10)

        def walk(o, path):
            if isinstance(o, dict):
                for k, v in o.items():
                    yield from walk(v, f'{path}.{k}')
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    yield from walk(v, f'{path}[{i}]')
            elif isinstance(o, str) and self.DOCSTRING_TRACE.search(o):
                yield path
        for name in names:
            with open(os.path.join(folder, name), encoding='utf-8') as fh:
                self.assertEqual(list(walk(json.load(fh), '')), [], name)

    def test_the_model_rule_is_its_own_sentence(self):
        self.assertIsNone(self.DOCSTRING_TRACE.search(bp.ROUTE_MODEL_RULE))
        self.assertNotIn('\n', bp.ROUTE_MODEL_RULE)
        self.assertNotIn('1.2', bp.ROUTE_MODEL_RULE)
        p = _Route.get()['F2']
        case = copy.deepcopy(p['sub'])
        case['pass'].update(friction_coefficient=0.03, measured_roll_force_n=p['force_n'],
                            measured_provenance='test')
        out = bp.route_friction_finish(bp.route_friction(case, p['cache'], []), case)
        self.assertIs(out['basis']['model_rule'], bp.ROUTE_MODEL_RULE)
        self.assertIs(out['basis']['search'], bp.ROUTE_SEARCH_RULE)
        self.assertIsNone(self.DOCSTRING_TRACE.search(bp.ROUTE_SEARCH_RULE))
        self.assertNotIn('\n', bp.ROUTE_SEARCH_RULE)
        for part in ('already matches', 'first pair', 'refused stretch', 'edge of the accepted'):
            self.assertIn(part, bp.ROUTE_SEARCH_RULE)
        with open(os.path.join(ROOT, 'artifacts', 'band_diagnosis',
                               'setup-check-forces-demo.result.json'), encoding='utf-8') as fh:
            demo = json.load(fh)
        self.assertEqual(demo['process']['route_friction']['basis']['model_rule'],
                         bp.ROUTE_MODEL_RULE)
        self.assertEqual(demo['process']['route_friction']['basis']['search'],
                         bp.ROUTE_SEARCH_RULE)


LOAD_SHARING = {'mu_b': 0.09, 'mu_v': 0.008, 'lambda0': 1.0, 'model': 'load_sharing_curve',
                'contact_friction': 0.04}


def closure_case(friction=0.03, valley=None, force=1.8e6, eyring=True):
    """The set-up demo with a logged roll force on the pass under study and the friction
    computed by the tool's law (the placeholder law, or the load-sharing law with ``valley``)."""
    raw = _raw()
    raw['pass'].update(measured_roll_force_n=force, measured_provenance='test',
                       friction_coefficient=friction)
    raw['tribology']['use_computed_friction'] = True
    if valley is not None:
        if eyring:
            raw['tribology']['lubricant'].update(eyring_stress_pa=1e6,
                                                 eyring_stress_pressure_coefficient=0.007,
                                                 limiting_shear_pressure_coefficient=0.045)
        raw['tribology']['friction_closure'] = dict(LOAD_SHARING, valley_model=valley)
    return bd.validate_case(raw)


def process(case):
    eff = copy.deepcopy(case)
    out = bd._process_inputs(eff, bd._BiteCache(eff), [])
    return eff, out, out['route_friction']['rows'][0]


class ClosureTest(unittest.TestCase):
    """Review: a logged roll force with the friction computed by the tool's law
    (``tribology.use_computed_friction``)."""

    def plain(self, text):
        self.assertEqual(TOKEN.findall(text), [], text)
        low = text.lower()
        for w in band_plain.FORBIDDEN + NOT_SAID:
            self.assertNotIn(w, low, text)
        self.assertNotRegex(text, r'\b[a-z]+_[a-z_]+\b')
        for num in re.findall(r'\d+(?:\.\d+)?', text):    # three significant figures
            self.assertLessEqual(len(num.replace('.', '').lstrip('0')), 3, (num, text))

    def test_entered_friction_and_the_law_name_the_law(self):
        """Finding A: the pass is computed at the law's friction (0.062); the row says so, keeps
        the entered 0.03 for comparison and the backed-out 0.0297 beside both."""
        eff, out, row = process(closure_case())
        law = out['friction']['operating']['computed_friction_coefficient']
        self.assertAlmostEqual(law, 0.062, delta=5e-4)
        self.assertEqual(eff['pass']['friction_coefficient'], law)
        self.assertEqual((row['friction_source'], row['friction_used'], row['entered_friction']),
                         ('computed_closure', law, 0.03))
        self.assertNotIn('difference_fraction', row)
        w = row['words']
        for part in ('Friction 0.062 from the tool\'s friction law',
                     'the friction you entered, 0.03, is not used',
                     'your logged roll force of 1.8 MN would give 0.0297',
                     'that value is not used.'):
            self.assertIn(part, w)
        self.assertNotIn('as you entered it', w)
        self.plain(w)
        self.assertEqual(bp.friction_cell_words(row), '0.062, from the tool\'s friction law '
                                                      '(not fitted)')
        fl = band_plain.friction_lines(row, marks=False)
        self.assertEqual(fl['source'], 'computed_closure')
        for part in ('Friction 0.0620 from the tool\'s friction law',    # the page's style
                     'the friction you entered, 0.0300, is not used',
                     'your logged roll force would give 0.0297', '), not used.'):
            self.assertIn(part, fl['line'])
        self.plain(fl['line'])
        view = band_plain._route_friction_view({'process': out, 'inputs': eff})
        self.assertIn('takes its friction from the tool\'s friction law', view['takeaway'])
        self.plain(view['takeaway'])

    def test_law_off_is_unchanged(self):
        raw = closure_case()
        raw['tribology']['use_computed_friction'] = False
        eff, out, row = process(raw)
        self.assertEqual((row['friction_source'], row['friction_used']), ('entered', 0.03))
        self.assertEqual(eff['pass']['friction_coefficient'], 0.03)
        self.assertTrue(row['words'].startswith('Friction 0.03 as you entered it; your logged '
                                                'roll force of 1.8 MN corresponds to 0.0297'))
        self.assertNotIn('friction law', row['words'])

    def test_law_without_a_value_keeps_the_entered_friction(self):
        """The law rejects the pass (an Eyring valley without an Eyring stress): the pass is
        computed at the entered friction and the row says that, and why."""
        eff, out, row = process(closure_case(valley='eyring', eyring=False))
        self.assertIn('rejected', out['friction']['operating'])
        self.assertEqual(eff['pass']['friction_coefficient'], 0.03)
        self.assertEqual((row['friction_source'], row['friction_used']), ('entered', 0.03))
        self.assertTrue(row['friction_law_gave_no_value'])
        self.assertIn('gave no value for this pass, so the friction you entered is used',
                      row['words'])
        self.plain(row['words'])

    def test_null_friction_seeds_a_pressure_dependent_law(self):
        """Finding B: friction null, logged force, load-sharing law with a pressure-dependent
        valley: the law starts from the backed-out friction and gives the friction; a start
        anywhere the model accepts gives the same friction within the law's own tolerance
        (measured: 0.015 against 0.0297, 5.5e-6 for eyring, 2.2e-5 for newtonian_capped)."""
        for valley in ('eyring', 'newtonian_capped'):
            eff, out, row = process(closure_case(None, valley))
            law = out['friction']['operating']['computed_friction_coefficient']
            self.assertAlmostEqual(law, 0.0415, delta=5e-4, msg=valley)
            self.assertEqual(eff['pass']['friction_coefficient'], law)
            self.assertEqual((row['friction_source'], row['friction_used']),
                             ('computed_closure', law))
            self.assertEqual(row['closure_start_friction'], row['back_out']['value'])
            self.assertNotIn('entered_friction', row)
            self.assertIn('that value is not used except as the friction law\'s starting value',
                          row['words'])
            self.plain(row['words'])
            fl = band_plain.friction_lines(row, marks=False)
            self.assertIn('used only as the friction law\'s starting value', fl['line'])
            other, _, _ = process(closure_case(0.015, valley))
            self.assertLessEqual(abs(other['pass']['friction_coefficient'] - law),
                                 bp.FRICTION_FIXED_POINT_TOL, valley)

    def test_null_friction_without_a_back_out_stops_plainly(self):
        with self.assertRaises(ValueError) as cm:
            process(closure_case(None, 'eyring', force=0.2e6))
        msg = str(cm.exception)
        for part in ('Friction for the pass under study', 'needs a friction to start from',
                     'no friction was entered', 'logged roll force of 200 kN',
                     'Enter a friction for this pass, or log a roll force the model can reach'):
            self.assertIn(part, msg)
        self.assertNotIn('finite positive number', msg)
        self.assertEqual(TOKEN.findall(msg), [])
        self.assertNotRegex(msg, r'\b[a-z]+\.[a-z_]+\b')

    def test_placeholder_law_without_an_entered_friction_is_unchanged(self):
        """The placeholder law needs no start: nothing is seeded, the law gives the friction."""
        eff, out, row = process(closure_case(None))
        self.assertEqual(row['friction_source'], 'computed_closure')
        self.assertNotIn('closure_start_friction', row)
        self.assertEqual(row['friction_used'],
                         out['friction']['operating']['computed_friction_coefficient'])


def _row(status, source='backed_out_of_logged_force', fs_source='entered', ends=True):
    reach = {'force_at_edge_n': 2.1e6, 'edge_friction': 0.047, 'edge_reason': 'the friction '
             'would reach the shear strength of the strip', 'edge_model_message': 'x'}
    bo = {'status': status, 'value': 0.031 if status == 'FOUND' else None, 'reach': reach,
          'model': 'experimental_mattress', 'bracket': [0.03, 0.032],
          'value_in_this_model': 0.03, 'engine_model': 'hitchcock'}
    row = {'label': 'F2', 'measured': {'measured_roll_force_n': 1.843e6},
           'flow_stress_used_pa': 1.8e8, 'flow_stress_source': fs_source,
           'model': 'experimental_mattress', 'back_out': bo, 'friction_source': source,
           'friction_used': 0.031 if source != 'entered' else 0.03,
           'roll_contact': {'status': 'NOT_COMPUTED_FOR_THIS_PASS'}}
    if source == 'entered' and status == 'FOUND':
        row['difference_fraction'] = 0.031 / 0.03 - 1
    if status == 'FOUND' and ends:
        row['flow_stress_ends'] = {'step_fraction': 0.05,
                                   'lower': {'status': 'FOUND', 'value': 0.033},
                                   'higher': {'status': 'BELOW_MODEL_REACH', 'value': None,
                                              'reach': reach}}
    return row


class WordsTest(unittest.TestCase):
    """L23 and L2: every status worded, the three parts named, no internal token."""

    def _clean(self, text):
        self.assertEqual(TOKEN.findall(text), [], text)
        low = text.lower()
        for w in band_plain.FORBIDDEN + NOT_SAID:
            self.assertNotIn(w, low, text)
        for w in ('None', 'null', 'n/a', 'nan'):
            self.assertNotIn(f' {w} ', f' {text} ', text)

    def test_backed_out_names_the_three_parts(self):
        for fs in bp.FLOW_STRESS_SOURCES:
            text = bp.route_friction_words(_row('FOUND', fs_source=fs))
            self._clean(text)
            self.assertIn('backed out of your logged roll force of 1.84 MN', text)
            self.assertIn('experimental foil roll-gap model (a screening model)', text)
            self.assertIn('180 MPa', text)
            self.assertIn('a 5 % lower flow stress gives 0.033', text)
            self.assertIn('5 % higher flow stress', text)
            self.assertIn(bp.ROLL_CONTACT_SENTENCE, text)
            self.assertEqual(bp.ESTIMATE_WORDS in text, fs == 'estimated')

    def test_every_status_is_worded(self):
        for st in bp.FORCE_STATUSES:
            for source in ('entered', 'computed_closure'):
                text = bp.route_friction_words(_row(st, source=source))
                self._clean(text)
                self.assertIn('logged roll force', text)
            if st != 'FOUND':
                self._clean(bp._status_words(_row(st)['back_out']))
                msg = bp.failed_back_out_message('F2', {'measured_roll_force_n': 1.8e6,
                                                        'mean_flow_stress_pa': 1.8e8},
                                                 _row(st)['back_out'])
                self._clean(msg)
                self.assertIn('Enter a friction for this pass', msg)

    def test_entered_shows_the_difference(self):
        text = bp.route_friction_words(_row('FOUND', source='entered'))
        self.assertIn('Friction 0.03 as you entered it', text)
        self.assertIn('corresponds to 0.031 (3.33 % higher)', text)


class InputTest(unittest.TestCase):
    """1.1: the new keys, the two changed rules (L1, L2: every message names the key and what
    is needed), kept only when entered (R5)."""

    def setUp(self):
        self.raw = _raw()

    def _err(self, raw, *parts):
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        for part in parts:
            self.assertIn(part, str(cm.exception))

    def test_committed_inputs_are_unchanged(self):
        """A case gives the inputs of its committed result (R5: the new keys only where the
        case enters them, as in the forces demo)."""
        for name, art in (('setup_check', 'setup-check-demo'),
                          ('setup_check_forces', 'setup-check-forces-demo'),
                          ('battery_foil', 'battery-foil-demo'), ('mill_data', 'mill-data-demo')):
            with open(os.path.join(ROOT, 'artifacts', 'band_diagnosis', f'{art}.result.json'),
                      encoding='utf-8') as fh:
                inputs = json.load(fh)['inputs']
            self.assertEqual(json.dumps(bd.validate_case(_raw(name)), sort_keys=True),
                             json.dumps(inputs, sort_keys=True), name)

    def test_friction_null_needs_a_force(self):
        raw = copy.deepcopy(self.raw)
        raw['schedule'][0]['friction_coefficient'] = None
        self._err(raw, 'schedule[0] needs friction_coefficient or measured_roll_force_n')
        raw = copy.deepcopy(self.raw)
        raw['pass']['friction_coefficient'] = None
        self._err(raw, 'pass needs friction_coefficient or measured_roll_force_n')

    def test_force_keys(self):
        for where in ('pass', 'schedule'):
            def put(**kw):
                raw = copy.deepcopy(self.raw)
                (raw['pass'] if where == 'pass' else raw['schedule'][1]).update(kw)
                return raw
            w = 'pass' if where == 'pass' else 'schedule[1]'
            self._err(put(measured_roll_force_n=0.0, measured_provenance='log'),
                      f'{w}.measured_roll_force_n must be > 0')
            self._err(put(measured_roll_force_n=1e6), f'{w}.measured_provenance')
            self._err(put(measured_roll_force_n=1e6, measured_provenance='log',
                          measured_forward_slip_fraction=1.0),
                      f'{w}.measured_forward_slip_fraction must be')
            self._err(put(measured_roll_force_n=1e6, measured_provenance='log',
                          measured_forward_slip_fraction=-0.2),
                      f'{w}.measured_forward_slip_fraction must be in (-0.2, 1)')
            self._err(put(measured_forward_slip_fraction=0.1),
                      f'{w}.measured_forward_slip_fraction needs {w}.measured_roll_force_n')
            self._err(put(measured_torque_per_work_roll_n_m=100.0),
                      f'{w}.measured_torque_per_work_roll_n_m needs')
            self._err(put(measured_roll_force_n=1e6, measured_provenance='log',
                          measured_torque_per_work_roll_n_m=-1.0),
                      f'{w}.measured_torque_per_work_roll_n_m must be > 0')
            self._err(put(measured_provenance='log'), f'{w}.measured_provenance needs')
            self._err(put(unknown_key=1), 'unknown keys')
            ok = bd.validate_case(put(measured_roll_force_n=1e6, measured_provenance='log',
                                      friction_coefficient=None))
            entry = ok['pass'] if where == 'pass' else ok['schedule'][1]
            self.assertEqual(entry['measured_roll_force_n'], 1e6)
            self.assertNotIn('measured_forward_slip_fraction', entry)

    def test_force_with_a_supplied_bite_is_refused(self):
        raw = _raw('battery_foil')
        if raw['model_options'].get('bite_response_override') is None:
            raw['model_options']['bite_response_override'] = {
                k: 1.0 for k in bd.OVERRIDE_KEYS}
        raw['pass'].update(measured_roll_force_n=1e6, measured_provenance='log')
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        self.assertIn('measured_roll_force_n', str(cm.exception))

    def test_flow_stress_null_and_the_estimate_marker(self):
        raw = copy.deepcopy(self.raw)
        raw['schedule'][2]['mean_flow_stress_pa'] = None
        self._err(raw, 'schedule[2] needs mean_flow_stress_pa', 'enter the flow stress',
                  'estimated figure', 'schedule[2].mean_flow_stress_estimated true',
                  'hardening law', 'use_computed_flow_stress true')
        raw = copy.deepcopy(self.raw)
        raw['schedule'][2]['mean_flow_stress_estimated'] = False
        self._err(raw, 'schedule[2].mean_flow_stress_estimated must be true')
        raw['schedule'][2].update(mean_flow_stress_estimated=True, mean_flow_stress_pa=None)
        self._err(raw, 'schedule[2].mean_flow_stress_estimated needs the estimated value')
        raw['schedule'][2]['mean_flow_stress_pa'] = 1.8e8
        out = bd.validate_case(raw)
        self.assertIs(out['schedule'][2]['mean_flow_stress_estimated'], True)
        self.assertNotIn('mean_flow_stress_estimated', out['schedule'][1])

    def test_flow_stress_null_with_a_hardening_law(self):
        raw = copy.deepcopy(self.raw)
        raw['hardening'] = {'law': 'voce', 'provenance': 'synthetic Voce parameters (not fitted)',
                            'initial_stress_pa': 1e8, 'saturation_stress_pa': 2.6e8,
                            'characteristic_strain': 0.6, 'stage_iv_slope_pa': 1e7,
                            'prior_equivalent_strain': 0.0, 'reference_thickness_m': 2.6e-4,
                            'use_computed_flow_stress': True}
        raw['schedule'][2]['mean_flow_stress_pa'] = None
        out = bd.validate_case(raw)
        self.assertIsNone(out['schedule'][2]['mean_flow_stress_pa'])
        raw['hardening']['use_computed_flow_stress'] = False
        self._err(raw, 'schedule[2] needs mean_flow_stress_pa')
        raw['hardening'].update(use_computed_flow_stress=True, reference_thickness_m=1.0e-4)
        raw['schedule'][2]['mean_flow_stress_pa'] = 1.68e8
        raw['schedule'][0]['mean_flow_stress_pa'] = None       # S1 enters at 260 um
        self._err(raw, 'schedule[0] needs mean_flow_stress_pa',
                  'hardening.reference_thickness_m')


class CasePassTest(unittest.TestCase):
    """1.4: is_case_pass with null frictions (the built case before a run)."""

    def test_null_frictions(self):
        p = {'entry_thickness_m': 3e-5, 'exit_thickness_m': 1.8e-5, 'mean_flow_stress_pa': 1.8e8,
             'friction_coefficient': None, 'entry_tension_pa': 3.8e7, 'exit_tension_pa': 4.2e7,
             'measured_roll_force_n': 1.8e6}
        case = {'pass': p}
        self.assertTrue(bw.is_case_pass(case, dict(p)))
        self.assertFalse(bw.is_case_pass(case, dict(p, measured_roll_force_n=1.9e6)))
        self.assertFalse(bw.is_case_pass(case, dict(p, friction_coefficient=0.03)))
        self.assertFalse(bw.is_case_pass({'pass': dict(p, friction_coefficient=0.03)}, dict(p)))
        self.assertFalse(bw.is_case_pass(case, dict(p, mean_flow_stress_pa=None)))
        q = dict(p, friction_coefficient=0.03)
        self.assertTrue(bw.is_case_pass({'pass': q}, dict(q)))


class EstimateTest(unittest.TestCase):
    """A3 (a): one figure, with its origin; the survey's own final-pass figure."""

    def test_equals_the_survey_for_every_product(self):
        for p in band_products.products():
            est = band_products.estimated_flow_stress(p.id)
            sigma, _, used, _ = band_survey.survey_flow_stress(p)
            self.assertEqual(est['value_pa'], sigma, p.id)
            self.assertEqual(est['origin'], 'published' if used else 'assumed', p.id)
            sp = band_survey.survey_pass(p)
            pr = band_survey.survey_material(p, sp['exit_thickness_m'])
            if pr is not None:     # the survey's battery rule gives the same figure today
                self.assertEqual(pr['tensile_strength_pa']['value_pa'], sigma, p.id)

    def test_demo_product_and_one_without_a_figure(self):
        est = band_products.estimated_flow_stress('battery_collector_foil')
        self.assertEqual((est['value_pa'], est['origin'], est['read_tag']),
                         (180e6, 'published', 'vendor_or_trade_page'))
        est = band_products.estimated_flow_stress('household_foil')
        self.assertEqual((est['value_pa'], est['origin'], est['read_tag']),
                         (180e6, 'assumed', None))
        self.assertEqual(band_products.estimated_flow_stress(None)['origin'], 'assumed')
        counts = [band_products.estimated_flow_stress(p.id)['origin']
                  for p in band_products.products()]
        self.assertEqual((counts.count('published'), counts.count('assumed')), (8, 19))


class HeldTableTest(unittest.TestCase):
    """A3 (c): the table of what the logged force holds is the measurement's (a08)."""

    def test_table_against_the_measurement(self):
        """Every class of the code's table carries the classification the measurement gives
        (a class without a value on the demo route is not classified), and the tolerance is
        ten times the resolution case's largest move."""
        with open(A08, encoding='utf-8') as fh:
            meas = json.load(fh)['classification']
        self.assertAlmostEqual(bp.FORCE_HELD_TOLERANCE, meas['tolerance'], delta=1e-6)
        for cls, v in meas['rows'].items():
            held = v['held'] if v['held'] is not True or v['flow_stress_-10%'] is not None \
                else True
            if cls in ('coil_ridges', 'troughs_creases'):   # no value on the demo route
                held = None
            self.assertEqual(bp.FORCE_HELD_RESULTS[cls]['held'], held, cls)
            if held is not None:
                big = max(x for x in (v['flow_stress_-10%'], v['flow_stress_+10%'])
                          if x is not None)
                self.assertAlmostEqual(bp.FORCE_HELD_RESULTS[cls]['flow_stress_10pct'], big,
                                       delta=0.005 * big + 1e-12, msg=cls)
        for part, v in meas['along_coil'].items():
            self.assertEqual(bp.FORCE_HELD_RESULTS['along_coil.' + part]['held'], v['held'])
        self.assertIs(bp.FORCE_HELD_RESULTS['screw_load']['held'], meas['screw_load']['held'])
        self.assertIs(bp.FORCE_HELD_RESULTS['mill_force']['held'], True)


class CoarseRunTest(unittest.TestCase):
    """One coarse diagnose: the pass under study and two route rows on logged forces."""

    def test_three_passes_on_forces(self):
        raw = _raw('along_coil')
        raw['setup_check'] = None
        forces = {'F1': 1150325.599127737, 'F2': 1843256.8799036415}
        raw['schedule'] = [r for r in raw['schedule'] if r['label'][:2] in forces]
        for r in raw['schedule']:
            r.update(friction_coefficient=None, measured_roll_force_n=forces[r['label'][:2]],
                     measured_provenance='synthetic: the demo force')
        raw['pass'].update(friction_coefficient=None, measured_roll_force_n=forces['F2'],
                           measured_provenance='synthetic: the demo force')
        # (record: the limit was 45 s); a ratio to a reference workload (tests/run_time.py)
        with Reference('lean set-up path on three logged forces') as ref:
            res = bd.diagnose(raw, path='setup', lean=True)
        run_time.check(self, 'lean set-up path on three logged forces', ref.record())
        json.dumps(res, allow_nan=False)
        block = res['process']['route_friction']
        self.assertEqual(block['status'], bp.ROUTE_FRICTION_STATUS)
        self.assertEqual([r['label'] for r in block['rows']],
                         ['case pass'] + [r['label'] for r in raw['schedule']])
        eff = res['effective_inputs']
        self.assertEqual(eff['pass']['friction_coefficient'], block['rows'][0]['back_out']['value'])
        for r, src in zip(block['rows'][1:], eff['schedule']):
            self.assertEqual(src['friction_coefficient'], r['friction_used'])
        self.assertEqual([r['is_case_pass'] for r in block['rows']], [True, False, True])
        self.assertIn(bp.ROUTE_FRICTION_FLAG, res['flags'])
        self.assertIsNone(res['inputs']['pass']['friction_coefficient'])
        for r in block['rows']:
            self.assertEqual(TOKEN.findall(r['words']), [])
            self.assertEqual(r['flow_stress_source'], 'entered')


if __name__ == '__main__':
    unittest.main()


class ReviewPackage3Test(unittest.TestCase):
    """SPEC26 package 3 review: the estimate's marker on the pass under study, and the clause a
    reason gains when the gauge sensitivities of a pass on a backed-out friction cannot be
    formed."""

    @classmethod
    def setUpClass(cls):
        cls.route = _Route.get()

    def test_the_marker_on_the_pass(self):
        raw = _raw('setup_check_forces')
        ref = bd.validate_case(copy.deepcopy(raw))
        self.assertNotIn(bp.ESTIMATE_MARKER, ref['pass'])              # absent equals today
        raw['pass'][bp.ESTIMATE_MARKER] = True
        out = bd.validate_case(copy.deepcopy(raw))
        self.assertIs(out['pass'][bp.ESTIMATE_MARKER], True)
        self.assertEqual({k: v for k, v in out['pass'].items() if k != bp.ESTIMATE_MARKER},
                         ref['pass'])
        raw['pass'][bp.ESTIMATE_MARKER] = False
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(copy.deepcopy(raw))
        self.assertIn(f'pass.{bp.ESTIMATE_MARKER} must be true', str(cm.exception))
        # the pass under study's record reads estimated and says so in its sentence
        p = self.route['F2']
        case = copy.deepcopy(p['sub'])
        case['pass'].update(friction_coefficient=None, measured_roll_force_n=p['force_n'],
                            measured_provenance='test')
        plain = bp.route_friction_finish(bp.route_friction(copy.deepcopy(case), p['cache'], []),
                                         case)['rows'][0]
        self.assertEqual(plain['flow_stress_source'], 'entered')
        self.assertIn('with your flow stress of 180 MPa', plain['words'])
        case['pass'][bp.ESTIMATE_MARKER] = True
        row = bp.route_friction_finish(bp.route_friction(case, p['cache'], []), case)['rows'][0]
        self.assertEqual((row['label'], row['flow_stress_source']), ('case pass', 'estimated'))
        self.assertIn('with an estimated flow stress of 180 MPa', row['words'])
        self.assertIn(bp.ESTIMATE_SENTENCE, row['words'])
        # the report prints the pass under study with the estimate named
        from physicroll import band_report
        html = band_report._route_friction_block({'process': {'route_friction': {
            'status': bp.ROUTE_FRICTION_STATUS, 'rows': [row], 'limitations': []}}})
        self.assertIn('<b>the pass under study</b>: Friction 0.0', html)
        self.assertIn('with an estimated flow stress of 180 MPa', html)
        self.assertNotIn('with your flow stress', html)

    def test_the_clause_on_the_flat_estimate_case(self):
        """S1 with the product's one figure (180 MPa against its own 150) and the force of the
        forces demo: the friction backed out lies below the lowest friction the sheet model
        accepted on the scan, which the clause says; a friction inside the accepted run gets
        the friction only; an entered friction gets nothing."""
        p = self.route['S1']
        sub = copy.deepcopy(p['sub'])
        src = dict(sub['pass'], mean_flow_stress_pa=180e6, friction_coefficient=None)
        force = _raw('setup_check_forces')['schedule'][0]['measured_roll_force_n']
        bo = bp.route_back_out(bd._BiteCache(sub), sub, src, force)
        self.assertEqual(bo['status'], 'FOUND')
        rf = {'friction_source': 'backed_out_of_logged_force', 'friction_used': bo['value'],
              'flow_stress_source': 'estimated', 'model': bo['model'], 'back_out': bo}
        lo = bo['reach']['accepted_friction_on_scan'][0]
        self.assertLess(bo['value'], lo)
        clause = sc._backed_out_clause(rf)
        self.assertEqual(clause, f' at the friction backed out of your logged roll force with an '
                                 f'estimated flow stress, {sc._g(bo["value"])}, which lies below '
                                 'the lowest friction the sheet roll-gap model accepted on the '
                                 f'scan of this pass ({sc._g(lo)}): at the lower edge of what it '
                                 'accepts')
        self.assertEqual(sc._g(bo['value']), '0.0193')
        inside = dict(rf, friction_used=0.03, flow_stress_source='entered')
        self.assertEqual(sc._backed_out_clause(inside),
                         ' at the friction backed out of your logged roll force, 0.03')
        self.assertEqual(sc._backed_out_clause(dict(rf, friction_source='entered')), '')
        self.assertEqual(sc._backed_out_clause(None), '')
        # in the reason of a pass whose gauge sensitivities could not be formed
        ctx = type('Ctx', (), {})()
        # (route_friction_rows keys the rows by pass identity, the route's row index)
        ctx.route_friction = {1: dict(rf, label='S1')}
        ctx.local_states = {'S1': {'setup_gauge_forces': {'status': 'FAILED',
                                                          'reason': 'gauge forces: x'}}}
        f, why = sc._forces_of(ctx, {'label': 'S1', 'row_index': 1, 'is_case_pass': False},
                               ctx.local_states['S1'])
        self.assertIsNone(f)
        self.assertTrue(why.startswith('the gauge sensitivities of this pass could not be formed'
                                       + clause + ' ('), why)
