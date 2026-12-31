"""The public nominal-state helpers of the recipe (SPEC27 package 1): one nominal roll-gap solve
per pass with the engine's model rule (``band_diagnosis.NominalPassStates``), the public names of
the bite credibility and the mill modulus, the bite view the offset friction law reads from a
nominal state (``band_process.state_bite_view``) and the pass heating of a nominal state by the
power balance (``band_process.nominal_heating``), each against the engine's own path.

Fixture: the five passes of the set-up check demo's route (``band_diagnosis_setup_check.json``,
S1 to F2, 260 -> 18 um), validated, no ``diagnose``. Every nominal state comes from the same
``_BiteCache.state`` the engine uses; the derived bites from ``_BiteCache.get``.

Tolerances (L13), measured on these five passes:
- the nominal state and the derived bite's operating point are the same ``_converged_bite`` /
  mattress solve with the same arguments (``chatter.derive_bite_response`` and
  ``foil_bite.derive_bite_response_mattress`` evaluate it once at the operating point), so force,
  slip and contact length are equal and the offset law's friction at 0.3, 4 and 10 m/s is equal
  (measured difference 0.0 on all five passes): compared with ``==``;
- strip exit temperature, power balance against the engine's slip dissipation: measured
  4.3e-5, 6.6e-5 and 7.1e-5 K on the three sheet-model passes and 8.3e-11 and 4.0e-9 K on the
  two foil-model passes; tolerances ten times the largest of each model, 1e-3 K and 5e-8 K;
  the friction power itself within the power-balance tolerance (1e-4 relative).
"""
import copy
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_width as bw
from physicroll import mill_limits as ml
from physicroll.foil_bite import EXTENDED_GAUGE_FLAG

ROOT = Path(__file__).resolve().parents[1]
# the inputs before SPEC29 A12 (friction 0.03, bite_model auto): what the numbers here were made with
SCEN = ROOT / 'tests' / 'fixtures' / 'scenarios_before_a12' / 'band_diagnosis_setup_check.json'
PASS_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
             'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s')
SHEET_TOLERANCE_K = 1e-3      # ten times 7.1e-5 K measured (module docstring)
FOIL_TOLERANCE_K = 5e-8       # ten times 4.0e-9 K measured


def _fixture():
    with open(SCEN, encoding='utf-8') as f:
        case = json.load(f)
    eff = bd.validate_case(copy.deepcopy(case))
    rows = {r['label']: r for r in eff['schedule']}
    return eff, [rows[lab] for lab in case['setup_check']['route_labels']]


def _src(eff, h0, h1, **kw):
    return dict(eff['pass'], entry_thickness_m=h0, exit_thickness_m=h1, **kw)


def _pass_case(eff, src):
    return dict(eff, **{'pass': dict(eff['pass'], **{k: src[k] for k in PASS_KEYS})})


_SHARED = {}


def _shared():
    """The five nominal states and derived bites, made once for the module (read only)."""
    if not _SHARED:
        eff, route = _fixture()
        nominal, cache = bd.NominalPassStates(eff), bd._BiteCache(eff)
        _SHARED.update(eff=eff, route=route,
                       states=[nominal.state(src) for src in route],
                       bites=[cache.get(bp.bite_pass(eff, src)) for src in route])
    return _SHARED


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sh = _shared()
        cls.eff, cls.route, cls.states, cls.bites = (sh['eff'], sh['route'], sh['states'],
                                                     sh['bites'])


class NominalStatesRule(Fixture):
    def test_named_models_equal_the_cache_state(self):
        sheet = _src(self.eff, 260e-6, 135e-6, mean_flow_stress_pa=150e6)
        foil = _src(self.eff, 30e-6, 18e-6)
        for src, models in ((sheet, ('hitchcock', 'mattress', 'half_space')),
                            (foil, ('mattress',))):
            for m in models:
                with self.subTest(exit_um=src['exit_thickness_m'] * 1e6, model=m):
                    ns, cache = bd.NominalPassStates(self.eff), bd._BiteCache(self.eff)
                    got = ns.state(src, m)
                    self.assertEqual(got, cache.state(bp.bite_pass(self.eff, src), m))
                    self.assertEqual(ns.solves, 1)
                    self.assertEqual(ns.models(m), (m,))

    def test_auto_gives_sheet_then_foil_model(self):
        self.assertEqual(self.eff['model_options']['bite_model'], 'auto')
        sheet = _src(self.eff, 260e-6, 135e-6, mean_flow_stress_pa=150e6)
        foil = _src(self.eff, 30e-6, 18e-6)
        ns = bd.NominalPassStates(self.eff)
        self.assertEqual(ns.state(sheet)['model'], 'hitchcock')
        self.assertEqual(ns.state(foil)['model'], 'experimental_mattress')
        self.assertEqual(ns.solves, 3)     # sheet; foil: the sheet model refused, then mattress
        self.assertEqual(ns.state(foil), ns.state(foil, 'auto'))
        self.assertEqual(ns.solves, 3)     # cached
        # why the helper exists: the cache's own state with 'auto' solves the sheet model only
        with self.assertRaises(ValueError):
            bd._BiteCache(self.eff).state(bp.bite_pass(self.eff, foil), 'auto')
        # SPEC29 package 11: 'auto' gains a third model below a 12 µm strip exit
        self.assertEqual(ns.model_rule,
                         'the sheet model (slab with Hitchcock flattening) where it accepts the '
                         'pass, else the experimental foil model (elastic foundation), else the '
                         'reduced half-space foil model below a 12 µm strip exit (SPEC29 package '
                         '11; not validated)')

    def test_auto_half_space_falls_back_to_the_half_space_model(self):
        foil = _src(self.eff, 30e-6, 18e-6)
        st = bd.NominalPassStates(self.eff).state(foil, 'auto_half_space')
        self.assertEqual(st['model'], 'reduced_half_space')
        self.assertEqual(st, bd._BiteCache(self.eff).state(bp.bite_pass(self.eff, foil),
                                                           'half_space'))

    def test_a_pass_both_models_refuse_raises_with_both_reasons(self):
        bad = _src(self.eff, 30e-6, 18e-6, friction_coefficient=0.15)
        with self.assertRaises(ValueError) as cm:
            bd.NominalPassStates(self.eff).state(bad)
        msg = str(cm.exception)
        self.assertIn('the sheet model (slab with Hitchcock flattening): slab/Hitchcock bite '
                      'domain requires exit thickness', msg)
        self.assertIn('the experimental foil model (elastic foundation): Coulomb shear', msg)
        with self.assertRaises(ValueError):
            bd.NominalPassStates(self.eff).state(bad, 'no_such_model')

    def test_returned_state_is_a_copy(self):
        ns = bd.NominalPassStates(self.eff)
        st = ns.state(self.route[0])
        st['flags'].append('X')
        st['force_n'] = 0.0
        self.assertNotIn('X', ns.state(self.route[0])['flags'])
        self.assertEqual(ns.state(self.route[0]), self.states[0])


class AgainstTheDerivedBite(Fixture):
    def test_the_rule_gives_the_derived_bites_model_on_the_five_demo_passes(self):
        self.assertEqual([bw.bite_model_name(b) for b in self.bites],
                         ['hitchcock'] * 3 + ['experimental_mattress'] * 2)
        self.assertEqual([s['model'] for s in self.states],
                         [bw.bite_model_name(b) for b in self.bites])

    def test_state_bite_view_gives_the_offset_law_the_derived_friction(self):
        trib = self.eff['tribology']
        for src, st, bite in zip(self.route, self.states, self.bites):
            view = bp.state_bite_view(st)
            self.assertEqual(bp.is_foil_model(view), bp.is_foil_model(bite))
            self.assertEqual(view.separating_force_n, bite.separating_force_n)
            case = _pass_case(self.eff, src)
            law_v, held_v = bp.offset_friction_law(trib, case, view)
            law_d, held_d = bp.offset_friction_law(trib, case, bite)
            self.assertEqual(held_v, held_d)
            for u in (0.3, 4.0, 10.0):
                with self.subTest(label=src['label'], u=u):
                    self.assertEqual(law_v(u), law_d(u))

    def test_view_flags(self):
        mat = bp.state_bite_view(self.states[-1])
        self.assertIn(bp.MATTRESS_FLAG, mat.flags)
        self.assertEqual(mat.flags.count(bp.MATTRESS_FLAG), 1)
        self.assertEqual(bw.bite_model_name(mat), 'experimental_mattress')
        hs = bp.state_bite_view(dict(self.states[-1], model='reduced_half_space'))
        self.assertIn(bp.HALF_SPACE_FLAG, hs.flags)
        sheet = bp.state_bite_view(self.states[0])
        self.assertEqual(sheet.flags, tuple(self.states[0]['flags']))
        self.assertEqual(bw.bite_model_name(sheet), 'hitchcock')
        self.assertEqual(sheet.source, 'derived')

    def test_nominal_heating_against_heating_row(self):
        s, trib = self.eff['stand'], self.eff['tribology']
        for src, st, bite in zip(self.route, self.states, self.bites):
            with self.subTest(label=src['label']):
                mine = bp.nominal_heating(self.eff, src, st)
                eng = bp.heating_row(self.eff, src, bite, trib, self.eff['model_options']['cells'],
                                     s['roll_youngs_modulus_pa'], s['roll_poisson_ratio'])
                tol = FOIL_TOLERANCE_K if bp.is_foil_model(bite) else SHEET_TOLERANCE_K
                self.assertAlmostEqual(mine['exit_temperature_k'], eng['exit_temperature_k'],
                                       delta=tol)
                self.assertLess(abs(mine['friction_power_per_width_w_m']
                                    - eng['friction_power_per_width_w_m'])
                                / eng['friction_power_per_width_w_m'],
                                ml.POWER_BALANCE_TOLERANCE)
                self.assertEqual(mine['plastic_power_per_width_w_m'],
                                 eng['plastic_power_per_width_w_m'])
                for k in ('strip_heat_fraction', 'entry_temperature_k', 'temperature_limit_k'):
                    self.assertEqual(mine[k], eng[k])
                self.assertLessEqual(set(mine), set(eng))     # the heating row's keys
                self.assertEqual(mine['friction_power_basis'], bp.NOMINAL_HEATING_BASIS)
                # the engine's own self-check agrees with the helper's balance exactly
                q, _ = ml.pass_quantities(self.eff, src, st, 1.0)
                pb = ml.power_balance(self.eff, src, q, mine)
                self.assertAlmostEqual(pb['relative_difference'], 0.0, delta=1e-12)


class OtherInputs(Fixture):
    """L14: what the heating helper does with the inputs where it is not the engine's row."""

    def test_with_the_computed_heat_share_as_the_engine(self):
        """SPEC29 A12 fix 4: the helper forms the share the engine's heating row is formed with."""
        eff = copy.deepcopy(self.eff)
        # an entered interface conductance: the share then needs no friction row
        eff['tribology'].update(use_computed_heat_partition=True, interface_conductance_w_m2k=5e4)
        h = bp.nominal_heating(eff, self.route[0], self.states[0])
        s = eff['stand']
        eng = bp.heating_row(eff, self.route[0], self.bites[0], eff['tribology'],
                             eff['model_options']['cells'], s['roll_youngs_modulus_pa'],
                             s['roll_poisson_ratio'])
        self.assertAlmostEqual(h['strip_heat_fraction'], eng['strip_heat_fraction'], delta=1e-3)
        self.assertGreater(h['strip_heat_fraction'],
                           self.eff['tribology']['strip_heat_fraction'])

    def test_no_tribology_as_heating_row(self):
        eff = dict(self.eff, tribology=None)
        s = eff['stand']
        mine = bp.nominal_heating(eff, self.route[0], self.states[0])
        eng = bp.heating_row(eff, self.route[0], self.bites[0], None, eff['model_options']['cells'],
                             s['roll_youngs_modulus_pa'], s['roll_poisson_ratio'])
        self.assertEqual(mine['exit_temperature_k'], eng['exit_temperature_k'])
        self.assertEqual(mine['strip_heat_fraction'], 0.0)

    def test_refusals(self):
        src, st = self.route[0], self.states[0]
        with self.assertRaisesRegex(ValueError, 'no torque'):
            bp.nominal_heating(self.eff, src, dict(st, torque_per_work_roll_nm=None))
        with self.assertRaisesRegex(ValueError, 'negative friction power'):
            bp.nominal_heating(self.eff, src, dict(st, torque_per_work_roll_nm=1.0))


class PublicNames(unittest.TestCase):
    def test_bite_credibility_equals_the_private_rule(self):
        flags = [EXTENDED_GAUGE_FLAG]
        for f, fpw in ((flags, 1.5e6), (flags, 3.0e6), (flags, 0.5e6), (flags, None),
                       ([], 3.0e6), (None, 1.5e6)):
            with self.subTest(flags=f, fpw=fpw):
                self.assertEqual(bd.bite_credibility(f, fpw), bd._bite_credibility(f, fpw))
        self.assertEqual(bd.bite_credibility(flags, 1.5e6)[0], bd.CREDIBILITY_INSIDE)
        self.assertEqual(bd.bite_credibility(flags, 3.0e6), (bd.CREDIBILITY_OUTSIDE, 3.0e6 / 2.3e6))
        self.assertEqual(bd.bite_credibility(flags, 0.5e6), (bd.CREDIBILITY_OUTSIDE, 0.5e6 / 0.9e6))

    def test_stand_mill_modulus(self):
        eff, _ = _fixture()
        self.assertEqual(bd.stand_mill_modulus_n_m(eff), bd._stand(eff).mill_modulus_n_m)
        self.assertGreater(bd.stand_mill_modulus_n_m(eff), 0.0)


if __name__ == '__main__':
    unittest.main()
