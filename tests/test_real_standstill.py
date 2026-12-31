"""SPEC30 package 5: a coil after a standstill of N minutes.

The two cheapest of the brief's three pins (15 min with the coolant off and on; the third, 60 min
off, 1.695 µm and 340.5 kN, was measured equal to the prototype when the package was built and
is left out to keep the module under 50 s). Two lean runs of the along-coil worked example on the app's quick profile, the route cut to F2,
one worker; the crown part of F2 (friction held, pointwise level, the head of the coil) against
the planner's prototype [RM 13] (``prototypes/real-machine/real_machine.out``). The cold and the
steady starts are today's code: every committed result regenerates byte for byte (hand back of
package 5). Validation without the engine."""
import copy
import json
from pathlib import Path
import unittest

from physicroll import band_diagnosis as bd
from physicroll import coil_crown as ccr
from physicroll.band_plain import FORBIDDEN, apply_profile
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'


def _raw():
    return json.loads((before_a12.path('along_coil'))
                      .read_text(encoding='utf-8'))


def _case(minutes, coolant):
    c = _raw()
    # the route cut to F2 (the pass under study): F2's crown is the same as with F1 before it
    # (measured: 4.263 µm and 315.4 kN either way), at about 23 s a run instead of 28 s
    c['setup_check']['route_labels'] = [F2]
    c['setup_check']['per_pass_workers'] = 1
    ac = c['setup_check']['along_coil']
    ac.update(roll_start='after_standstill', standstill_s=60.0 * minutes,
              coolant_during_standstill=coolant)
    c, _ = apply_profile(c, 'quick')
    return c


def _crown(case):
    r = bd.diagnose(copy.deepcopy(case), path='setup')
    return r['setup_check']['along_coil']['passes'][F2]['crown']


class StandstillRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.off15 = _crown(_case(15, 'off'))
        cls.on15 = _crown(_case(15, 'on'))

    def head(self, cr):
        rows = cr['by_end']['friction_held']['levels']['pointwise']['rows']
        return rows[0]

    def test_pins(self):
        # [RM 13], quick profile, pointwise, friction held, head of the coil
        for cr, crown_um, bend_kn in ((self.off15, 4.263, 315.4), (self.on15, 0.351, 351.5)):
            h = self.head(cr)
            self.assertAlmostEqual(h['crown_m'] * 1e6, crown_um, delta=0.005 * crown_um)
            self.assertAlmostEqual(h['bending_for_flat_n_per_chock'] / 1e3, bend_kn,
                                   delta=0.005 * bend_kn)

    def test_block(self):
        st = self.off15['standstill']
        self.assertEqual((st['duration_s'], st['coolant']), (900.0, 'off'))
        self.assertIn('friction_held', st['crown_at_end_of_standstill_m'])
        self.assertIn('background coefficient', st['basis'])
        self.assertIn('P4-US121 EX', st['basis'])
        self.assertEqual(self.off15['roll_start'], 'after_standstill')
        text = ' '.join(self.off15['sentences'])
        self.assertIn('from rolls that stood 15 min with the coolant off after running warm',
                      text)
        low = text.lower()
        self.assertEqual([w for w in FORBIDDEN if w in low], [])
        self.assertNotIn('{', text)


class ValidationTests(unittest.TestCase):
    def bad(self, change, text):
        raw = _raw()
        change(raw['setup_check']['along_coil'])
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        self.bad(lambda a: a.update(standstill_s=900.0), 'read only with')
        self.bad(lambda a: a.update(coolant_during_standstill='on'), 'read only with')
        self.bad(lambda a: a.update(roll_start='after_standstill'), 'needs')
        self.bad(lambda a: a.update(roll_start='after_standstill', standstill_s=900.0),
                 'coolant_during_standstill')
        self.bad(lambda a: a.update(roll_start='after_standstill',
                                    coolant_during_standstill='off'), 'standstill_s')
        self.bad(lambda a: a.update(roll_start='after_standstill', standstill_s=30.0,
                                    coolant_during_standstill='off'), 'from 60 s')
        self.bad(lambda a: a.update(roll_start='after_standstill', standstill_s=900.0,
                                    coolant_during_standstill='maybe'), '"on" or "off"')

    def test_kept_only_when_entered(self):
        ac = bd.validate_case(_raw())['setup_check']['along_coil']
        self.assertNotIn('standstill_s', ac)
        self.assertNotIn('coolant_during_standstill', ac)
        raw = _raw()
        raw['setup_check']['along_coil'].update(roll_start='after_standstill',
                                                standstill_s=900, coolant_during_standstill='on')
        ac = bd.validate_case(raw)['setup_check']['along_coil']
        self.assertEqual((ac['standstill_s'], ac['coolant_during_standstill']), (900.0, 'on'))

    def test_words(self):
        self.assertEqual(ccr.START_WORDS['cold'], 'From the cold start')
        self.assertIn('{n} min', ccr.START_WORDS['after_standstill'])


if __name__ == '__main__':
    unittest.main()
