"""SPEC29 package 11: the roll gap of single-sheet passes to an 8 µm strip, at two friction
values.

Below a 12 µm strip exit, under the model rule 'auto', a pass that the sheet model and the
default foil model (experimental mattress) refuse is solved by the second foil model (reduced
half-space), unvalidated; the engine's derived bite (``_BiteCache.get``) and the nominal solves
(``NominalPassStates``, the recipe search's) follow the same rule. A thin pass is shown at the
friction pair of its temper beside the case's own friction (reference only). Nominal solves,
one derived bite per pass and one lean set-up run of a two-pass fixture; under 60 s.
"""
import json
import time
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_width as bw
from physicroll import limitations as lim
from physicroll import setup_check as sc
from physicroll import thin_gauge as tg

ROOT = Path(__file__).resolve().parents[1]
FOIL = ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json'
SETUP = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
# the planner's probe (SPEC29 section 0.4): the battery-foil demo mill, 185 MPa, 38 / 42 MPa
PROBE = {'mean_flow_stress_pa': 185e6, 'entry_tension_pa': 38e6, 'exit_tension_pa': 42e6}
_EFF = {}


def _eff():
    if not _EFF:
        with open(FOIL, encoding='utf-8') as f:
            _EFF['eff'] = bd.validate_case(json.load(f))
    return _EFF['eff']


def _src(h0, h1, mu, **kw):
    return dict(_eff()['pass'], entry_thickness_m=h0, exit_thickness_m=h1,
                friction_coefficient=mu, **dict(PROBE, **kw))


def _per_width(force_n):
    return force_n / _eff()['pass']['width_m']


class Fallback(unittest.TestCase):
    def test_8_um_at_0_03_falls_back_to_the_second_foil_model(self):
        eff, src = _eff(), _src(13.8e-6, 8e-6, 0.03)
        cache = bd._BiteCache(eff)
        b = cache.get(bp.bite_pass(eff, src))
        self.assertEqual(bw.bite_model_name(b), 'reduced_half_space')
        self.assertAlmostEqual(_per_width(b.separating_force_n) / 15.47e6, 1.0, delta=1e-3)
        reason = list(cache.fallbacks.values())[0]
        self.assertIn('sheet model', reason)
        self.assertIn('experimental mattress model', reason)
        self.assertIn('SPEC29 package 11', reason)
        self.assertEqual(len(cache.thin_fallbacks), 1)
        view = tg.force_records_view(8e-6, tg.KIND_OF_MODEL_BITE,
                                     _per_width(b.separating_force_n))
        self.assertEqual(view['position'], tg.ABOVE_RECORDS)
        self.assertEqual(view['mill_capacity']['position'], tg.ABOVE_CAPACITY)

    def test_8_um_at_0_02_stays_on_the_default_foil_model(self):
        eff, src = _eff(), _src(13.8e-6, 8e-6, 0.02)
        cache = bd._BiteCache(eff)
        b = cache.get(bp.bite_pass(eff, src))
        self.assertEqual(bw.bite_model_name(b), 'experimental_mattress')
        self.assertAlmostEqual(_per_width(b.separating_force_n) / 3.468e6, 1.0, delta=1e-3)
        self.assertEqual(cache.thin_fallbacks, set())

    def test_12_um_and_above_unchanged(self):
        eff = _eff()
        # 12 µm: not below the threshold; the default foil model solves it
        cache = bd._BiteCache(eff)
        b = cache.get(bp.bite_pass(eff, _src(20.7e-6, 12e-6, 0.03)))
        self.assertEqual(bw.bite_model_name(b), 'experimental_mattress')
        # 18 µm refused by both models stays refused (no fallback above 12 µm)
        bad = _src(30e-6, 18e-6, 0.15)
        with self.assertRaises(ValueError) as cm:
            bd._BiteCache(eff).get(bp.bite_pass(eff, bad))
        self.assertNotIn('half-space', str(cm.exception))
        with self.assertRaises(ValueError):
            bd.NominalPassStates(eff).state(bad)
        self.assertIsNone(tg.friction_pair_block('x', _src(20.7e-6, 12e-6, 0.03), 'H18',
                                                 None, width_m=1.0))

    def test_named_rules_unchanged(self):
        eff, src = _eff(), _src(13.8e-6, 8e-6, 0.03)
        q = bp.bite_pass(eff, src)
        with self.assertRaises(ValueError):
            bd._BiteCache(eff).get(q, 'mattress')
        self.assertEqual(bw.bite_model_name(bd._BiteCache(eff).get(q, 'half_space')),
                         'reduced_half_space')
        ns = bd.NominalPassStates(eff)
        self.assertEqual(ns.models('mattress'), ('mattress',))
        self.assertEqual(ns.models('auto_half_space'), ('hitchcock', 'half_space'))
        self.assertEqual(ns.models('auto'), ('hitchcock', 'mattress', bd.THIN_HALF_SPACE))
        self.assertIn('below a 12 µm strip exit', ns.model_rule)

    def test_below_the_reach_nothing_runs(self):
        eff, src = _eff(), _src(12.1e-6, 7e-6, 0.02)
        with self.assertRaises(ValueError) as cm:
            bd._BiteCache(eff).get(bp.bite_pass(eff, src))
        self.assertIn('8 um floor', str(cm.exception))
        with self.assertRaises(ValueError):
            bd.NominalPassStates(eff).state(src)


class SameModelBothWays(unittest.TestCase):
    def test_nominal_and_derived_give_the_same_model_on_five_thin_passes(self):
        eff = _eff()
        for h0, h1, mu in ((13.8e-6, 8e-6, 0.03), (13.8e-6, 8e-6, 0.02), (17.2e-6, 10e-6, 0.03),
                           (15.5e-6, 9e-6, 0.03), (12e-6, 8e-6, 0.015)):
            with self.subTest(exit_um=h1 * 1e6, mu=mu):
                src = _src(h0, h1, mu)
                st = bd.NominalPassStates(eff).state(src)
                b = bd._BiteCache(eff).get(bp.bite_pass(eff, src))
                self.assertEqual(st['model'], bw.bite_model_name(b))
                self.assertAlmostEqual(st['force_n'] / b.separating_force_n, 1.0, delta=1e-3)


class FrictionPair(unittest.TestCase):
    def _block(self, temper, mu=0.03):
        ns = bd.NominalPassStates(_eff())
        src = _src(13.8e-6, 8e-6, mu)
        return tg.friction_pair_block(
            'T 13.8->8', src, temper,
            lambda m: ns.state(dict(src, friction_coefficient=m)), width_m=1.2,
            credibility=bd.bite_credibility)

    def test_hard_temper(self):
        b = self._block('H18')
        self.assertEqual((b['temper_class'], b['pair']), ('hard', [0.015, 0.02]))
        rows = {r['role']: r for r in b['rows']}
        self.assertEqual([r['friction_coefficient'] for r in b['rows']], [0.015, 0.02, 0.03])
        self.assertEqual(rows['pair_low']['model'], 'experimental_mattress')
        self.assertEqual(rows['case']['model'], 'reduced_half_space')
        self.assertIn(tg.FALLBACK_FLAG, rows['case']['marks'])
        self.assertIn(tg.PAIR_SLIP_MARK, rows['case']['marks'])     # slip 0.42
        self.assertEqual(rows['case']['force_records']['position'], tg.ABOVE_RECORDS)
        self.assertEqual(b['flags'], [tg.FALLBACK_FLAG])
        self.assertIn('not measured, not the friction of your mill', b['sentence'])
        self.assertIn('not validated', rows['case']['sentence'])
        # every row carries its credibility mark; the conclusion names the friction entered
        self.assertEqual(rows['case']['bite_credibility'], bd.CREDIBILITY_OUTSIDE)
        self.assertIn('not credible, not used', rows['case']['sentence'])
        self.assertEqual(rows['pair_low']['bite_credibility'], bd.CREDIBILITY_INSIDE)
        self.assertEqual(b['conclusion'],
                         'At the friction entered (0.03) the default foil model gives no roll '
                         'gap at this gauge and the second model\'s force (15.5 kN/mm) is not '
                         'credible; at 0.015, the friction values fitted to published set-ups '
                         'for this temper, the force is 1.08 kN/mm, inside the published '
                         'records. ' + tg.FRICTION_FIRST)
        self.assertTrue(b['sentence'].startswith(b['conclusion']))
        json.dumps(b)

    def test_soft_temper(self):
        b = self._block('O', mu=0.02)
        self.assertEqual((b['temper_class'], b['pair']), ('other', [0.02, 0.03]))
        rows = {r['role']: r for r in b['rows']}
        self.assertEqual(rows['pair_high']['model'], 'reduced_half_space')
        self.assertEqual(rows['case']['model'], 'experimental_mattress')
        self.assertIsNone(b['conclusion'])        # the friction entered gives a credible force

    def test_a_refusal_is_a_row_with_its_reason(self):
        def refuse(mu):
            raise ValueError('reduced half-space fallback also rejected: no convergence')
        b = tg.friction_pair_block('T', _src(13.8e-6, 8e-6, 0.05), 'H18', refuse, width_m=1.0)
        for r in b['rows']:
            self.assertIsNone(r['force_per_width_n_m'])
            self.assertIn(tg.NO_RESULT_AT_FRICTION, r['sentence'])
            self.assertEqual(r['bite_source']['source'], tg.NO_ROLL_GAP)

    def test_flags_are_registered_inside_blocks(self):
        for f in tg.THIN_PASS_FLAGS:
            # SPEC29 package 18: translated by the app now, so in FLAG_REGISTER (moved from
            # BLOCK_FLAG_REGISTER with the same row)
            self.assertEqual(lim.FLAG_REGISTER[f], ('L-THIN-03',))
            self.assertNotIn(f, lim.BLOCK_FLAG_REGISTER)
        doc = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| L-THIN-03 |', doc)
        self.assertIn('| L-THIN-04 |', doc)
        self.assertIn(f'| `{tg.FALLBACK_FLAG}` |', lim.block_text(doc, 'flag-index'))


def two_pass_fixture():
    """The set-up demo's mill with a route of two single-sheet passes, 25 -> 13.8 -> 8 µm, the
    last at friction 0.03 (the case pass); coarse numerics as in test_setup_check_passes."""
    from tests.test_setup_check_passes import COARSE, QUICK
    c = bd.load_case(SETUP)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    base = c['schedule'][4]
    t1 = dict(base, label='T1 0.025->0.0138 mm', entry_thickness_m=25e-6,
              exit_thickness_m=13.8e-6, mean_flow_stress_pa=182e6)
    t2 = dict(base, label='T2 0.0138->0.008 mm', entry_thickness_m=13.8e-6,
              exit_thickness_m=8e-6, mean_flow_stress_pa=185e6)
    c['schedule'] = [t1, t2]
    for k in sc.SUB_PASS_KEYS:
        c['pass'][k] = t2[k]
    c['setup_check'].update(route_labels=[t1['label'], t2['label']], per_pass='case_pass_only',
                            per_pass_workers=None, sensitivity=None)
    return c


class LeanSetUpRun(unittest.TestCase):
    def test_one_lean_set_up_state_of_an_8_um_pass(self):
        t = time.time()
        r = bd.diagnose(two_pass_fixture(), path='setup', lean=True)
        cost = time.time() - t
        print(f'\n[measured] one lean set-up state of a 13.8 -> 8 µm pass: {cost:.1f} s')
        self.assertIn(bp.HALF_SPACE_FLAG, r['bite']['flags'])
        self.assertIn('SPEC29 package 11', r['bite_fallback_reason'])
        fr = r['foil_regime']
        self.assertEqual(fr['gauge_floor']['bite_source']['source'], tg.SECOND_FOIL_MODEL)
        tp = fr['thin_pass_friction_pair']
        self.assertEqual([b['label'] for b in tp['passes']], ['T2 0.0138->0.008 mm'])
        self.assertEqual(tp['flags'], [tg.FALLBACK_FLAG])
        self.assertNotIn(tg.FALLBACK_FLAG, r['flags'])        # inside its block only
        # the gate of the cause path is as before: the thin half-space bite is marked
        self.assertEqual(r['case_bite_credibility']['mark'], bd.CREDIBILITY_OUTSIDE)
        json.loads(bd.result_json(r))
        # the set-up check's model-domain row reads the engine's block by label
        ctx = type('Ctx', (), {})()
        ctx.result = r
        for p in ({'label': 'T2 0.0138->0.008 mm', 'row_index': 0, 'is_case_pass': True},
                  {'label': 'case pass', 'row_index': 0, 'is_case_pass': True}):
            self.assertEqual(sc.pass_thin_friction_pair(ctx, p)['label'], 'T2 0.0138->0.008 mm')
        self.assertIsNone(sc.pass_thin_friction_pair(
            ctx, {'label': 'T1 0.025->0.0138 mm', 'row_index': 1, 'is_case_pass': False}))


class NotCredibleFallbackNotUsed(unittest.TestCase):
    """SPEC29 package 11, ruling B: a roll gap from the thin-pass fallback that is marked not
    credible is shown with its marks and not used by the mill-limit check, the thermal check,
    the set-up check's rows of that pass and the recipe search (before the package such a pass
    had no roll gap at all). One full set-up run of the two-pass fixture (13.8 -> 8 µm at
    friction 0.03, 15.5 kN/mm) on the set-up demo's mill, which has a mill force limit."""

    @classmethod
    def setUpClass(cls):
        c = two_pass_fixture()
        c['setup_check']['recipe'] = None
        cls.r = bd.diagnose(c, path='setup')

    def test_the_fallback_is_shown_and_listed_not_used(self):
        r = self.r
        self.assertIn(bp.HALF_SPACE_FLAG, r['bite']['flags'])
        self.assertEqual(r['case_bite_credibility']['mark'], bd.CREDIBILITY_OUTSIDE)
        nu = {x['label']: x['reason'] for x in r['foil_regime']['thin_fallback_not_used']}
        self.assertEqual(nu, {'case pass': tg.FALLBACK_NOT_USED_REASON,
                              'T2 0.0138->0.008 mm': tg.FALLBACK_NOT_USED_REASON})

    def test_mill_limit_check_reads_no_roll_gap(self):
        ml = self.r['mill_limits']
        for p in ml['passes']:
            if p['label'] in ('case pass', 'T2 0.0138->0.008 mm'):
                self.assertEqual(p['bite_status'], 'NO_BITE')
                self.assertEqual(p['no_bite_reason'], tg.FALLBACK_NOT_USED_REASON)
                self.assertIsNone(p['force_n'])
                for c in p['checks']:
                    if c['quantity'] in ('separating_force_n', 'torque_per_work_roll_nm',
                                         'roll_mechanical_power_w', 'motor_power_w'):
                        self.assertNotIn(c['status'], ('WITHIN_DECLARED_LIMIT',
                                                       'OUTSIDE_DECLARED_LIMIT'))
                        if c.get('limit') is not None:      # an entered limit: the reason
                            self.assertIn(tg.FALLBACK_NOT_USED_REASON, c['reason'])
        for x in ml['summary']:
            self.assertNotEqual(x['pass'], 'T2 0.0138->0.008 mm')

    def test_thermal_check_reads_no_temperature(self):
        for t in self.r['thermal_check']['strip_exit_temperatures']:
            if t['label'] in ('case pass', 'T2 0.0138->0.008 mm'):
                self.assertIsNone(t['value'])
                self.assertEqual(t['verdict'], 'NOT_ASSESSABLE')
                self.assertEqual(t['reason'], tg.FALLBACK_NOT_USED_REASON)

    def test_set_up_rows_of_the_pass_read_not_used(self):
        s = self.r['setup_check']
        p = next(x for x in s['passes'] if x['label'] == 'T2 0.0138->0.008 mm')
        rows = {x['class_id']: x for x in p['rows']}
        seen = 0
        for cid in ('mill_force', 'mill_torque', 'mill_power', 'chatter', 'fire'):
            if cid in rows:
                seen += 1
                self.assertEqual(rows[cid]['status'], 'NOT_ASSESSABLE', cid)
                self.assertEqual(rows[cid]['reason'], tg.FALLBACK_NOT_USED_REASON, cid)
                self.assertIsNone(rows[cid].get('margin'), cid)
        self.assertGreaterEqual(seen, 3)
        for x in p['rows']:
            if x['class_id'] in ('mill_force', 'mill_torque', 'mill_power', 'chatter'):
                self.assertNotIn(x['status'], ('WITHIN_LIMIT', 'OUTSIDE_LIMIT'))

    def test_recipe_search_reads_no_roll_gap(self):
        from physicroll import recipe_search as rs
        eff = bd.validate_case(two_pass_fixture())
        ev = rs.PassEvaluator(eff, {'friction': {'value': 0.03}, 'friction_source': 'x',
                                    'mill_limits': eff['mill_limits'], 'eta': 1.0,
                                    'blocking': []}, friction_factor=1.0)
        ev.mu = 0.03
        src = dict(eff['pass'])
        out = ev.evaluate(None, None, src=src)
        self.assertEqual(out['refused'], tg.FALLBACK_NOT_USED_REASON)
        self.assertFalse([c for c in out['checks'] if c.get('tier') == 'entered_mill_limits'
                          and c.get('status') in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT')])


if __name__ == '__main__':
    unittest.main()
