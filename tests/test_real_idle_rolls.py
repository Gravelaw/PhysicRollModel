"""SPEC30 package 4: the rolls the strip turns, in the reel budget.

From the committed along-coil result's timeline, reels and gauge elasticities and the validated
along-coil worked example through ``reel_budget`` only (no ``diagnose``). Pins from the
planner's prototype [RM 7] (``prototypes/real-machine/real_machine.out``)."""
import copy
import json
from pathlib import Path
import unittest

from physicroll import reel_budget as rb
from physicroll.band_diagnosis import validate_case
from physicroll.band_plain import FORBIDDEN

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
# the planner's steel shell (250 mm, J/R² 82.0 kg) and drag torques: ASSUMED [RM 7]
STEEL_SHELL = {'name': 'deflector roll', 'side': 'exit', 'diameter_m': 0.25,
               'inertia_kg_m2': 82.0 * 0.125 ** 2}


def _art():
    return json.loads((ART / 'along-coil-demo.result.json').read_text(encoding='utf-8'))


def _raw():
    return json.loads((ROOT / 'scenarios' / 'band_diagnosis_along_coil.json')
                      .read_text(encoding='utf-8'))


def _case(rolls=None):
    raw = _raw()
    if rolls is not None:
        raw['setup_check']['along_coil']['idle_rolls'] = {'rolls': rolls,
                                                          'provenance': 'assumed'}
    return validate_case(raw)


def _strip_gauge_left(x):
    if isinstance(x, dict):
        return {k: _strip_gauge_left(v) for k, v in x.items() if k != 'gauge_error_left'}
    if isinstance(x, list):
        return [_strip_gauge_left(v) for v in x]
    return x


class Fixture:
    r = _art()
    ent = r['setup_check']['along_coil']['passes'][F2]
    tl = ent['timeline']
    reels = ent['reels']['reels']
    el = next(x for x in r['setup_check']['gauge_tolerance']['passes']
              if x['label'] == F2)['elasticities']
    p = r['inputs']['pass']
    b = p['width_m']
    Fe = p['entry_tension_pa'] * b * p['entry_thickness_m']
    Fx = p['exit_tension_pa'] * b * p['exit_thickness_m']


class PinTests(unittest.TestCase, Fixture):
    def block(self, rolls):
        return rb.idle_block({'rolls': rolls, 'provenance': 'assumed'}, self.tl,
                             {'entry': self.Fe, 'exit': self.Fx}, self.el,
                             {'entry': self.reels['unwind'], 'exit': self.reels['rewind']})

    def test_exit_side_steel_shell(self):
        g = self.block([STEEL_SHELL])['ramps']['ramp_up']['exit']
        self.assertAlmostEqual(self.Fx, 907.2, delta=0.05)
        self.assertAlmostEqual(g['strip_acceleration_m_s2'], 0.5, places=12)
        self.assertAlmostEqual(g['difference_n'], -41.0, delta=0.05)
        self.assertAlmostEqual(g['share_of_set_tension'], -0.0452, delta=5e-5)
        ge = g['gauge_error']
        self.assertAlmostEqual(abs(ge['gap_open']['fraction']), 0.00653, delta=5e-6)
        self.assertAlmostEqual(abs(ge['rolls_touch']['fraction']), 0.00447, delta=5e-6)
        self.assertIsNotNone(ge['gap_open']['sum_of_magnitudes_fraction'])

    def test_entry_side(self):
        roll = dict(STEEL_SHELL, side='entry')
        g = self.block([roll])['ramps']['ramp_up']['entry']
        self.assertAlmostEqual(self.Fe, 1368.0, delta=0.5)
        self.assertAlmostEqual(g['strip_acceleration_m_s2'], 0.3, places=12)
        self.assertAlmostEqual(g['difference_n'], 24.6, delta=0.05)
        self.assertAlmostEqual(g['share_of_set_tension'], 0.0180, delta=5e-5)

    def test_drag_and_tube(self):
        t = rb.idle_roll_terms([dict(STEEL_SHELL, drag_torque_n_m=1.0)], 'exit', 0.0)
        self.assertAlmostEqual(t['rolls'][0]['drag_term_n'], 8.00, places=9)
        tube = {'name': 'x', 'side': 'exit', 'diameter_m': 0.25, 'mass_kg': 88.8,
                'form': 'tube', 'wall_m': 0.01}
        t = rb.idle_roll_terms([tube], 'exit', 0.5)
        self.assertAlmostEqual(t['rolls'][0]['j_over_r2_kg'], 82.0, delta=0.05)
        for form, k in (('solid', 0.5), ('thin_shell', 1.0)):
            t = rb.idle_roll_terms([dict(tube, form=form)], 'exit', 1.0)
            self.assertAlmostEqual(t['rolls'][0]['j_over_r2_kg'], k * 88.8, places=9)

    def test_signs(self):
        drag = dict(STEEL_SHELL, drag_torque_n_m=1.0)
        b = self.block([drag, dict(drag, side='entry')])
        up, dn = b['ramps']['ramp_up'], b['ramps']['deceleration']
        # speeding up lowers the exit and raises the entry tension at the roll gap
        self.assertLess(up['exit']['difference_n'], 0)
        self.assertGreater(up['entry']['difference_n'], 0)
        # slowing down reverses the inertia term, not the drag term
        for side in ('exit', 'entry'):
            iu = up[side]['terms']['inertia_sum_n']
            idn = dn[side]['terms']['inertia_sum_n']
            self.assertLess(iu * idn, 0)
            self.assertEqual(up[side]['terms']['drag_sum_n'], dn[side]['terms']['drag_sum_n'])
        self.assertAlmostEqual(b['steady']['exit']['difference_n'], -8.0, places=9)
        self.assertAlmostEqual(b['steady']['entry']['difference_n'], 8.0, places=9)

    def test_words(self):
        b = self.block([STEEL_SHELL])
        s = ' '.join(b['sentences'])
        # the reel budget's own unit words (setup_check.q): 41.0 N reads 0.041 kN
        self.assertIn('While speeding up, the exit strip at the roll gap carries 0.041 kN less '
                      'than the rewind makes (4.52 % of the set tension), 0.653 % of the gauge '
                      'with the gap open.', s)
        self.assertIn('not compared with a mill', s)
        self.assertIn('No drag torque is entered for deflector roll', s)
        low = s.lower()
        self.assertEqual([w for w in FORBIDDEN if w in low], [])
        self.assertNotIn('None', s)


class ReelTests(unittest.TestCase, Fixture):
    def test_without_rolls_the_committed_reel(self):
        case = _case()
        self.assertNotIn('idle_rolls', case['setup_check']['along_coil'])
        for side, name, F in (('exit', 'rewind', self.Fx), ('entry', 'unwind', self.Fe)):
            got = rb.reel(case, side, self.tl, F, self.b, None)
            self.assertEqual(json.dumps(got, sort_keys=True),
                             json.dumps(_strip_gauge_left(self.reels[name]), sort_keys=True))

    def test_points_carry_the_rolls(self):
        case = _case([STEEL_SHELL])
        got = rb.reel(case, 'exit', self.tl, self.Fx, self.b, None)
        up = [p for p in got['points'] if p['phase'] == 'ramp_up']
        self.assertTrue(up)
        for p in up:
            self.assertAlmostEqual(p['idle_rolls']['difference_n'], -41.0, delta=0.05)
        ent = rb.reel(case, 'entry', self.tl, self.Fe, self.b, None)
        self.assertNotIn('idle_rolls', ent['points'][0])
        # the reel's own numbers do not change
        base = rb.reel(_case(), 'exit', self.tl, self.Fx, self.b, None)
        for a, b in zip(base['points'], got['points']):
            self.assertEqual(a['torque_motor_shaft_n_m'], b['torque_motor_shaft_n_m'])


class ValidationTests(unittest.TestCase):
    def bad(self, roll, text):
        raw = _raw()
        raw['setup_check']['along_coil']['idle_rolls'] = {'rolls': [roll],
                                                          'provenance': 'x'}
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        base = {'name': 'x', 'side': 'exit', 'diameter_m': 0.25}
        self.bad(dict(base, inertia_kg_m2=1.0, mass_kg=80.0, form='solid'), 'both given')
        self.bad(base, 'needs inertia_kg_m2, or mass_kg with form')
        self.bad(dict(base, mass_kg=80.0, form='tube'), 'wall_m is needed for a tube')
        self.bad(dict(base, mass_kg=80.0, form='tube', wall_m=0.125), 'below the roll')
        self.bad(dict(base, side='middle', inertia_kg_m2=1.0), 'side must be')
        self.bad(dict(base, diameter_m=3.0, inertia_kg_m2=1.0), 'diameter_m')

    def test_empty_is_not_kept(self):
        raw = _raw()
        raw['setup_check']['along_coil']['idle_rolls'] = {'rolls': [], 'provenance': 'x'}
        self.assertNotIn('idle_rolls', validate_case(raw)['setup_check']['along_coil'])


if __name__ == '__main__':
    unittest.main()
